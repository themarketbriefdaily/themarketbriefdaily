"""
Live execution runner.

Workflow (called daily, e.g. via cron at 21:00 London time, just before US close):
    1. Load prices and SPY volume from your data source
    2. strategy.load(prices, volume=spy_volume)
    3. Fetch current broker positions -> weights
    4. strategy.current_signal(prev_weights=current_weights)
    5. Convert weight deltas to share quantities using current prices
    6. Execute sells first (free up cash), then buys, mid-peg limit orders
    7. Log everything; send alert on any failure

Idempotency: re-running the same day will produce no trades because
prev_weights == target_weights after first run. The hysteresis bands also
prevent re-trading on noise.

Idempotency lock: a JSON file in /home/z/my-project/quant/.state/ records
the last successful run date; if you run twice on the same day, the second
run is a no-op (unless --force).
"""
from __future__ import annotations
import json
import logging
import os
import re
import sys
import argparse
import time
from functools import wraps
from datetime import datetime, timezone, date
from pathlib import Path
from dataclasses import asdict, replace

import pandas as pd
import numpy as np

# --- Load .quant_env (T212_API_KEY, T212_API_SECRET, etc.) BEFORE importing strategy/broker ---
# Looks for .quant_env in the same folder as this runner.py script.
# Works on Windows (C:\...\Trading212\.quant_env) and Linux/Mac.
_SCRIPT_DIR = Path(__file__).resolve().parent

def _load_env_file(env_path: Path):
    """Parse a simple KEY=VALUE .env file and populate os.environ (without overwriting)."""
    if not env_path.exists():
        return
    # utf-8-sig handles BOM that Windows Notepad likes to add
    with open(env_path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            # Remove inline comments (e.g. KEY=value REM comment)
            # Only strip if there's whitespace before REM/#
            if " REM " in val or " # " in val:
                val = re.split(r"\s+(?:REM|#)\s", val, maxsplit=1)[0].strip()
            os.environ.setdefault(key, val)

# Try .quant_env first (what dashboard.py + setup_windows.bat create), then .env as fallback
_load_env_file(_SCRIPT_DIR / ".quant_env")
_load_env_file(_SCRIPT_DIR / ".env")

import strategy
from broker import BrokerAdapter, OrderTicket, make_broker, OrderResult
from costs import DEFAULT
from verified_quotes import validate_quote
from zoneinfo import ZoneInfo

log = logging.getLogger("quant.runner")
# State + logs live next to runner.py (works on Windows and Linux)
STATE_DIR = _SCRIPT_DIR / ".state"
STATE_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR = _SCRIPT_DIR / ".logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
RUN_LOCK_FILE = STATE_DIR / "runner.lock"
RUN_LOCK_STALE_SECONDS = 6 * 60 * 60
EXECUTION_ATTEMPTS_FILE = STATE_DIR / "execution_attempts.json"


def _acquire_run_lock() -> str | None:
    """Atomically prevent overlapping scheduler/manual runner processes."""
    token = f"{os.getpid()}:{time.time_ns()}"
    payload = json.dumps({
        "token": token,
        "pid": os.getpid(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    for attempt in range(2):
        try:
            fd = os.open(str(RUN_LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            return token
        except FileExistsError:
            try:
                age = time.time() - RUN_LOCK_FILE.stat().st_mtime
            except OSError:
                return None
            if attempt == 0 and age > RUN_LOCK_STALE_SECONDS:
                try:
                    RUN_LOCK_FILE.unlink()
                    log.warning("removed stale runner lock (age %.1f hours)", age / 3600)
                    continue
                except OSError:
                    pass
            return None
    return None


def _release_run_lock(token: str) -> None:
    try:
        state = json.loads(RUN_LOCK_FILE.read_text())
        if state.get("token") == token:
            RUN_LOCK_FILE.unlink()
    except (FileNotFoundError, OSError, ValueError, json.JSONDecodeError):
        pass


def single_instance(func):
    @wraps(func)
    def guarded(*args, **kwargs):
        token = _acquire_run_lock()
        if token is None:
            log.error("another runner process is active; skipping safely")
            return {"status": "run_in_progress", "date": date.today().isoformat()}
        try:
            return func(*args, **kwargs)
        finally:
            _release_run_lock(token)
    return guarded


def load_execution_attempts() -> dict:
    try:
        data = json.loads(EXECUTION_ATTEMPTS_FILE.read_text())
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, OSError, ValueError, json.JSONDecodeError):
        return {}


def save_execution_attempts(state: dict) -> None:
    temp = EXECUTION_ATTEMPTS_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(state, indent=2, default=str))
    temp.replace(EXECUTION_ATTEMPTS_FILE)


def is_marketable_retry(state: dict, ticker: str, side: str,
                        today: date, max_age_days: int = 4) -> bool:
    """Escalate only a recent, same-direction, confirmed-unfilled attempt."""
    record = state.get(ticker, {})
    if record.get("status") != "UNFILLED" or record.get("side") != side:
        return False
    try:
        age = (today - date.fromisoformat(record["date"])).days
    except (KeyError, TypeError, ValueError):
        return False
    return 1 <= age <= max_age_days


def record_execution_attempt(state: dict, ticker: str, side: str,
                             status: str, confirmed: bool, today: date) -> None:
    if confirmed:
        state.pop(ticker, None)
    else:
        state[ticker] = {
            "side": side,
            "status": str(status).upper(),
            "date": today.isoformat(),
        }
    save_execution_attempts(state)


# --------------------------------------------------------------------------- #
# Data loading — REPLACE this with your real price source                     #
# --------------------------------------------------------------------------- #
def load_market_data(start: str = "2005-01-01") -> tuple[dict[str, pd.Series], pd.Series]:
    """
    Fetch all price series and SPY volume needed by strategy.load().
    Default impl uses yfinance; swap for your own data vendor.

    Tickers (Yahoo Finance):
        SPY, ^VIX, ^VIX3M, DBMF, GLD, TLT, HYG, GBPUSD=X, GSG plus
        the actual LSE execution listings where Yahoo carries them.
    """
    import yfinance as yf
    yf_cache = Path(os.environ.get("T212_DATA_CACHE_DIR", STATE_DIR / "yfinance"))
    yf_cache.mkdir(parents=True, exist_ok=True)
    yf.set_tz_cache_location(str(yf_cache))
    tickers = ["SPY", "^VIX", "^VIX3M", "^IRX", "DBMF", "GLD", "TLT", "HYG",
               "GBPUSD=X", "GSG", "VUSA.L", "3SPY.L", "DBMG.L", "SGLN.L", "IDTL.L"]
    df = yf.download(tickers, start=start, auto_adjust=False, progress=False)
    px = df["Close"] if "Close" in df.columns.get_level_values(0) else df
    adj = df["Adj Close"] if "Adj Close" in df.columns.get_level_values(0) else px

    cutoff = pd.Timestamp(datetime.now(ZoneInfo("America/New_York")).date())
    signal_adj = adj.loc[adj.index < cutoff]
    signal_px = px.loc[px.index < cutoff]
    prices = {
        # Total-return inputs are adjusted for dividends/distributions. VIX,
        # FX and live execution quotes remain raw closes.
        "SPY":    signal_adj["SPY"].dropna(),
        "VIX":    signal_px["^VIX"].dropna(),
        "VIX3M":  signal_px["^VIX3M"].dropna(),
        "IRX":    (signal_px["^IRX"] / 100.0).dropna(),
        "DBMF":   signal_adj["DBMF"].dropna(),
        "GLD":    signal_adj["GLD"].dropna(),
        "TLT":    signal_adj["TLT"].dropna(),
        "HYG":    signal_adj["HYG"].dropna(),
        "GBPUSD": signal_px["GBPUSD=X"].dropna(),
        "GSG":    signal_adj["GSG"].dropna(),
    }
    # Convert the actual T212 listings to GBP-per-share. Yahoo's LSE feed uses
    # pence for 3SPY/DBMG/SGLN, while IDTL is the USD trading line.
    execution_quotes = {
        "VUSA.L": px.get("VUSA.L"),
        "3SPY.L": px.get("3SPY.L") / 100.0 if "3SPY.L" in px else None,
        "DBMG.L": px.get("DBMG.L") / 100.0 if "DBMG.L" in px else None,
        "SGLN.L": px.get("SGLN.L") / 100.0 if "SGLN.L" in px else None,
        "IDTL.L": (px.get("IDTL.L") / px.get("GBPUSD=X").reindex(px.index).ffill()
                   if "IDTL.L" in px and "GBPUSD=X" in px else None),
    }
    for ticker, series in execution_quotes.items():
        if series is not None and not series.dropna().empty:
            prices[ticker] = series.dropna()
    volume = df["Volume"]["SPY"].loc[df.index < cutoff].dropna()
    if volume.empty:
        raise RuntimeError("SPY volume is unavailable; refusing to silently disable VP-MACD")
    validate_signal_data(prices,volume,cutoff)
    return prices, volume


def validate_signal_data(prices,volume,cutoff):
    from market_calendar import previous_session
    expected=previous_session(cutoff)
    for key in ('SPY','VIX','VIX3M','IRX','DBMF','GLD','TLT','HYG','GBPUSD','GSG'):
        series=prices[key].dropna()
        if series.empty or series.index[-1]<expected or series.index[-1]>=cutoff:
            raise ValueError('Missing, stale or incomplete signal data: '+key)
        if not np.isfinite(series.iloc[-1]) or series.iloc[-1]<=0:
            if key!='IRX' or not np.isfinite(series.iloc[-1]) or series.iloc[-1]<0:
                raise ValueError('Invalid signal data: '+key)
    if volume.empty or volume.index[-1]!=prices['SPY'].index[-1] or volume.iloc[-1]<=0:
        raise ValueError('Missing or stale SPY volume')


def load_prices(start: str = "2005-01-01") -> dict[str, pd.Series]:
    """Backward-compatible price-only loader for diagnostics and external callers."""
    prices, _ = load_market_data(start=start)
    return prices


# --------------------------------------------------------------------------- #
# Reconciliation                                                              #
# --------------------------------------------------------------------------- #
def broker_weights(broker: BrokerAdapter) -> dict[str, float]:
    """Map broker positions back to sleeve weights using ISA_TICKERS."""
    acct = broker.get_account()
    if acct.nav <= 0:
        return {k: 0.0 for k in strategy.ISA_TICKERS}
    out = {k: 0.0 for k in strategy.ISA_TICKERS}
    for p in acct.positions:
        if p.sleeve:
            out[p.sleeve] = out.get(p.sleeve, 0.0) + p.market_value / acct.nav
    out["cash"] = acct.cash / acct.nav
    return out


def weights_to_shares(delta_weights,broker,prices=None):
    acct=broker.get_account()
    if acct.nav<=0:return []
    holdings={p.ticker:p.quantity for p in acct.positions};tickets=[]
    from safeguards import SafeguardConfig
    per_order=SafeguardConfig.from_env().max_order_size_pct_nav
    for sleeve,dw in delta_weights.items():
        if sleeve=='cash' or abs(dw)<1e-6:continue
        ticker,_=strategy.ISA_TICKERS[sleeve]
        if hasattr(broker,'get_quote'):
            quote=broker.get_quote(ticker);price=quote.mid_gbp
        else:
            price=(prices or {}).get(ticker) or broker.get_price(ticker)
        if not price or price<=0:raise ValueError('No verified execution quote for '+ticker)
        side='BUY' if dw>0 else 'SELL';qty=abs(dw)*acct.nav/price
        if side=='SELL':qty=min(qty,holdings.get(ticker,0.))
        # Slice all large orders; risk-reducing exits are never discarded whole.
        maximum=per_order*.995*acct.nav/price
        if maximum<=0:raise ValueError('Invalid order-size limit')
        while qty>1e-6:
            chunk=min(qty,maximum);chunk=int(chunk*1e6)/1e6
            if chunk<1e-6:break
            tickets.append(OrderTicket(ticker,side,chunk,order_type='LIMIT',time_in_force='DAY',sleeve=sleeve))
            qty-=chunk
    return sorted(tickets,key=lambda t:t.side=='BUY')


def is_confirmed_fill(result: OrderResult) -> bool:
    """True only when the broker confirms a positive executed quantity."""
    return (result.ok and not result.remaining_open and str(result.status).upper() in {"FILLED", "PARTIALLY_FILLED"}
            and result.filled_qty > 0)


def scale_buy_tickets_to_cash(tickets: list[OrderTicket], cash: float,
                              prices: dict[str, float],
                              reserve_pct: float = 0.02) -> list[OrderTicket]:
    """Scale a buy basket proportionally to available cash.

    This preserves target proportions, leaves a small buffer for price movement,
    and prevents a sequence of earlier buys from starving later sleeves.
    """
    buys = [t for t in tickets if t.side == "BUY"]
    required = sum(t.quantity * max(0.0, prices.get(t.ticker, 0.0)) for t in buys)
    available = max(0.0, cash * (1.0 - max(0.0, min(reserve_pct, 0.25))))
    scale = min(1.0, available / required) if required > 0 else 0.0
    if scale < 1.0:
        log.warning("buy basket requires £%.2f but £%.2f is available; scaling to %.2f%%",
                    required, available, scale * 100)
    return [replace(t, quantity=t.quantity * scale) for t in buys
            if t.quantity * scale > 1e-6]


# --------------------------------------------------------------------------- #
# State & idempotency                                                         #
# --------------------------------------------------------------------------- #
def load_state() -> dict:
    f = STATE_DIR / "last_run.json"
    if f.exists():
        return json.loads(f.read_text())
    return {}


def save_state(state: dict) -> None:
    f = STATE_DIR / "last_run.json"
    f.write_text(json.dumps(state, indent=2, default=str))


def already_ran_today() -> bool:
    state = load_state()
    last = state.get("date")
    return last == date.today().isoformat()


# --------------------------------------------------------------------------- #
# Deployment state — tracks gradual ramp from £1.5k -> £5k                    #
# --------------------------------------------------------------------------- #
def load_deployment_state() -> dict:
    """Persistent state for gradual deployment mode."""
    f = STATE_DIR / "deployment.json"
    if f.exists():
        return json.loads(f.read_text())
    return {
        "first_run_date": None,
        "peak_nav": 0.0,
        "nav_history": [],   # list of {date, nav}
        "total_contributed": 0.0,
        "total_deposited": 0.0,  # initial + manual deposits (set by fix_state.py or manually)
    }


def save_deployment_state(dep_state: dict) -> None:
    f = STATE_DIR / "deployment.json"
    f.write_text(json.dumps(dep_state, indent=2, default=str))


def update_deployment_state(current_nav,net_contributions=None):
    if not np.isfinite(current_nav) or current_nav<=0:raise ValueError('Invalid account value')
    dep=load_deployment_state();today=date.today().isoformat()
    dep.setdefault('first_run_date',today)
    if dep['first_run_date'] is None:dep['first_run_date']=today
    history=dep.setdefault('nav_history',[])
    prior=history[-1]['nav'] if history else None
    old_contributions=dep.get('total_deposited')
    flows=float(net_contributions-old_contributions) if net_contributions is not None and old_contributions is not None else None
    unit=float(dep.get('performance_index',1.))
    adjusted_start=None
    if prior and flows is not None:
        # End-of-observation flow convention: an approximation when no NAV at flow time exists.
        interval_return=(current_nav-flows)/prior-1.
        if interval_return<=-1.:raise ValueError('Cashflow interval needs manual reconciliation')
        unit*=1.+interval_return
        adjusted_start=prior+flows
    dep['performance_index']=unit
    dep['performance_peak']=max(float(dep.get('performance_peak',unit)),unit)
    dep['cashflow_method']='end-of-observation approximation; not exact time-weighted return'
    dep['peak_nav']=max(float(dep.get('peak_nav',0.)),current_nav)
    entry={'date':today,'nav':current_nav,'performance_index':unit}
    if history and history[-1]['date']==today:history[-1]=entry
    else:history.append(entry)
    dep['nav_history']=history[-252:]
    if net_contributions is not None:dep['total_deposited']=round(float(net_contributions),2)
    dep['simple_profit_gbp']=current_nav-float(dep.get('total_deposited',0.))
    save_deployment_state(dep)
    return {**dep,'days_running':(date.today()-datetime.fromisoformat(dep['first_run_date']).date()).days,
        'current_drawdown':unit/dep['performance_peak']-1.,'start_nav_adjusted':adjusted_start}


# --------------------------------------------------------------------------- #
# Alerting hook — wire to your channel (Slack/email/Telegram)                 #
# --------------------------------------------------------------------------- #
def alert(msg: str, level: str = "INFO") -> None:
    log.log(getattr(logging, level, logging.INFO), "ALERT: %s", msg)
    # Send to Telegram if configured
    try:
        from costs_alerts import get_alerter
        get_alerter().send(msg, level)
    except Exception as e:
        log.debug("Telegram alert failed: %s", e)


# --------------------------------------------------------------------------- #
# Main execution loop                                                         #
# --------------------------------------------------------------------------- #
@single_instance
def run_once(broker_mode: str = "paper", force: bool = False,
             dry_run: bool = False, api_key: str | None = None,
             multi_account: bool = False,
             deploy_target: float | None = None,
             execution_mode: str = "HYBRID") -> dict:
    """
    One daily execution. Returns a structured report.

    Args:
        multi_account   : if True, use the hybrid ISA + IBKR allocator
                          (requires T212_API_KEY + IBKR Gateway running)
        deploy_target   : if set (e.g. 5000), enable gradual deployment mode
                          ramping from current NAV to deploy_target over ~90 days
        execution_mode  : "HYBRID" (default) | "MID_PEG" | "AGGRESSIVE_LIMIT" | "PATIENT_LIMIT"
                          HYBRID auto-selects per-sleeve based on liquidity
    """
    today = date.today().isoformat()
    if not force and already_ran_today():
        log.info("already ran today (%s), skipping (use --force to override)", today)
        return {"status": "skipped", "date": today}

    log.info("=== run_once start %s ===", datetime.now(timezone.utc).isoformat())

    # Check kill switch FIRST — if active, skip everything
    try:
        from kill_switch_control import is_kill_switch_active, get_kill_switch_state
        if is_kill_switch_active():
            ks = get_kill_switch_state()
            log.warning("KILL SWITCH ACTIVE — skipping all trading. Reason: %s", ks.get("reason"))
            save_state({
                "date": today, "ran_at": datetime.now(timezone.utc).isoformat(),
                "status": "kill_switch_active",
                "kill_switch": ks,
            })
            return {"status": "kill_switch_active", "date": today, "kill_switch": ks}
    except (ImportError,OSError,ValueError):
        return {"status":"stop_state_unknown","date":today}

    # 1. Load prices
    prices, spy_volume = load_market_data()
    strategy.load(prices, volume=spy_volume)
    log.info("VP-MACD signal enabled with %d SPY volume observations", len(spy_volume))

    if multi_account:
        return {'status':'unsupported_multi_account_after_repair','date':today}

    return _run_single_account(broker_mode=broker_mode, force=force,
                                dry_run=dry_run, api_key=api_key, today=today,
                                deploy_target=deploy_target,
                                execution_mode=execution_mode)


def _run_single_account(broker_mode, force, dry_run, api_key, today,
                         deploy_target=None, execution_mode="HYBRID"):
    """Single-account flow (paper/demo/live). Supports gradual deployment."""
    if broker_mode == "paper":
        broker = make_broker("paper")
    else:
        from execution import HybridExecutionAdapter
        key = api_key or os.environ.get("T212_API_KEY")
        secret = os.environ.get("T212_API_SECRET")
        if not key:
            raise RuntimeError(f"T212_API_KEY not set; need api_key for {broker_mode} mode")
        if not secret:
            log.warning("T212_API_SECRET not set - modern T212 keys need it for Basic Auth")
        broker = HybridExecutionAdapter(
            api_key=key,
            api_secret=secret or "",
            broker_mode="live" if broker_mode == "live" else "demo",
            execution_mode=execution_mode,
        )

    if hasattr(broker,"unresolved_intents") and broker.unresolved_intents():
        try:
            if hasattr(broker,'reconcile_intents'):broker.reconcile_intents()
        except Exception:
            return {"status":"reconciliation_required","date":today}
        if broker.unresolved_intents():return {"status":"reconciliation_required","date":today}

    if not broker.health_check():
        alert("broker health_check FAILED — aborting", "ERROR")
        return {"status": "broker_failed", "date": today}

    # Never layer a new rebalance over outstanding live orders. Their reserved
    # cash/quantity is not represented reliably by the portfolio snapshot.
    if broker_mode != "paper":
        try:
            open_orders = broker.get_open_orders()
        except Exception as e:
            alert(f"could not verify open orders — aborting safely: {e}", "ERROR")
            return {"status": "open_orders_unknown", "date": today, "error": str(e)}
        if open_orders:
            log.warning("%d open broker orders found; skipping this rebalance", len(open_orders))
            return {"status": "pending_orders", "date": today,
                    "open_order_ids": [str(o.get("id", "")) for o in open_orders]}

    acct = broker.get_account()
    if any(not p.sleeve for p in acct.positions):
        return {"status":"unmapped_holdings","date":today}
    current_nav = acct.nav
    log.info("current NAV: £%.2f", current_nav)

    net_contributions = None
    if broker_mode == "live" and hasattr(broker, "get_net_contributions"):
        try:
            net_contributions = broker.get_net_contributions()
            log.info("broker net contributions: £%.2f", net_contributions)
        except Exception as e:
            log.error("could not reconcile broker contributions; retaining prior value: %s", e)
            return {"status": "cashflow_reconciliation_required", "date": today}

    # Update deployment state (tracks days_running, peak_nav, drawdown)
    dep_info = update_deployment_state(current_nav, net_contributions)
    log.info("deployment: days_running=%d peak_nav=£%.2f drawdown=%.2f%%",
             dep_info["days_running"], dep_info["peak_nav"],
             dep_info["current_drawdown"] * 100)

    cur_w = broker_weights(broker)
    log.info("current weights: %s", {k: round(v, 4) for k, v in cur_w.items()})

    # Get signal — gradual deployment or normal
    if deploy_target is not None and deploy_target > current_nav:
        from deployment import current_signal_gradual
        signal = current_signal_gradual(
            target_capital=deploy_target,
            current_capital=current_nav,
            days_running=dep_info["days_running"],
            strategy_drawdown=dep_info["current_drawdown"],
            prev_weights=cur_w,
        )
        log.info("DEPLOYMENT MODE: target=£%.0f current=£%.0f scale=%.2f "
                 "deploy £%.0f (add £%.0f today)",
                 deploy_target, current_nav, signal["deployment_scale"],
                 signal["target_deployed_gbp"], signal["amount_to_add_gbp"])
        # If the strategy says "don't add more today" and weights are within
        # hysteresis, we have nothing to do
        if signal["amount_to_add_gbp"] < 1.0 and not signal["trade_tickets"]:
            log.info("no new capital to deploy and no rebalance needed")
            save_state({"date": today, "ran_at": datetime.now(timezone.utc).isoformat(),
                        "trades": [], "signal": signal, "deployment": dep_info})
            return {"status": "no_trades", "date": today, "signal": signal,
                    "deployment": dep_info}
    else:
        signal = strategy.current_signal(prev_weights=cur_w, model=DEFAULT)
        # If deploy_target set but already reached, log it
        if deploy_target is not None:
            log.info("DEPLOYMENT COMPLETE: current £%.0f >= target £%.0f — running normal mode",
                     current_nav, deploy_target)

    log.info("regime=%s conviction=%.2f credit_gate=%s",
             signal["regime"], signal["conviction"], signal["credit_gate_active"])

    if not signal["trade_tickets"]:
        log.info("no trades — all deltas within hysteresis bands")
        save_state({"date": today, "ran_at": datetime.now(timezone.utc).isoformat(),
                    "trades": [], "signal": signal, "deployment": dep_info})
        return {"status": "no_trades", "date": today, "signal": signal,
                "deployment": dep_info}

    px_map = signal.get("proxy_prices", {})
    try:
        order_tickets = weights_to_shares({t['sleeve']:t['delta_weight'] for t in signal['trade_tickets']},broker,px_map)
    except ValueError as exc:
        result={'date':today,'status':'quote_unavailable','error':str(exc),'orders':[]}
        save_state(result)
        return result

    if dry_run:
        log.info("DRY RUN — not placing orders")
        report = {"status": "dry_run", "date": today, "signal": signal,
                  "orders": [asdict(t) for t in order_tickets],
                  "deployment": dep_info}
        return report

    results = []
    estimated_position_values = {p.ticker: p.market_value for p in acct.positions}
    execution_attempts = load_execution_attempts()
    from costs_alerts import record_trade_cost, alert_trade_executed, alert_trade_failed
    from costs import DEFAULT as COST_MODEL

    def execute_and_record(t: OrderTicket) -> bool:
        ref_price = execution_prices.get(t.ticker)
        live_nav=current_nav
        quote=None
        if broker_mode!='paper':
            try:
                quote=broker.get_quote(t.ticker)
                broker.invalidate_cache()
                refreshed=broker.get_account();live_nav=refreshed.nav
                ref_price=quote.mid_gbp
                estimated_position_values.update({p.ticker:p.market_value for p in refreshed.positions})
            except Exception as exc:
                results.append({'ticker':t.ticker,'side':t.side,'status':'BLOCKED','error':'Quote/account refresh unavailable','confirmed_fill':False})
                return False
        expected_spread_bps = COST_MODEL.spreads_bps.get(t.sleeve, 20.0)

        # Safeguards used to exist only as an unused module. Enforce them here,
        # immediately before every live order submission.
        if broker_mode != "paper":
            from safeguards import check_pre_trade, log_blocked_trade
            decision = check_pre_trade(
                ticker=t.ticker, sleeve=t.sleeve or "", side=t.side,
                qty=t.quantity, nav=live_nav,
                expected_spread_bps=expected_spread_bps,
                current_price=ref_price,
                price_timestamp=quote.as_of if quote else None,
                actual_half_spread_bps=quote.half_spread_bps if quote else None,
                vix_level=float(strategy.vix.dropna().iloc[-1]),
                baseline_nav=dep_info.get('start_nav_adjusted'),
                current_position_value=estimated_position_values.get(t.ticker, 0.0),
                leverage_multiplier=3.0 if t.sleeve == "ndx3" else 1.0,
                net_contributions=net_contributions,
            )
            if not decision.approved:
                blocking = decision.blocking_check
                reason = blocking.reason if blocking else "pre-trade safeguard"
                if blocking:
                    log_blocked_trade({
                        "ticker": t.ticker, "sleeve": t.sleeve,
                        "side": t.side, "qty": t.quantity,
                        "notional_gbp": abs(t.quantity * (ref_price or 0)),
                    }, blocking)
                results.append({
                    "ticker": t.ticker, "side": t.side, "qty": t.quantity,
                    "ok": False, "confirmed_fill": False, "status": "BLOCKED",
                    "filled_qty": 0.0, "avg_price": None,
                    "error": reason, "sleeve": t.sleeve,
                })
                alert(f"trade blocked: {t.ticker} {t.side} {t.quantity} -> {reason}", "ERROR")
                return False

        if broker_mode == "paper":
            res = broker.place_order(t)
        elif hasattr(broker, "execute"):
            marketable_retry = is_marketable_retry(
                execution_attempts, t.ticker, t.side, date.today()
            )
            if marketable_retry:
                log.warning(
                    "Using capped marketable LIMIT for %s %s after prior confirmed cancellation",
                    t.side, t.ticker,
                )
            res = broker.execute(
                t, cached_price=execution_prices.get(t.ticker),
                marketable_retry=marketable_retry,
            )
        else:
            res = broker.execute_mid_peg(t)

        confirmed = is_confirmed_fill(res)
        unresolved = res.remaining_open or res.status == "UNCONFIRMED"
        if confirmed and hasattr(broker, "invalidate_cache"):
            broker.invalidate_cache()

        result_entry = {
            "ticker": t.ticker, "side": t.side, "qty": t.quantity,
            "ok": res.ok, "confirmed_fill": confirmed,
            "status": res.status, "filled_qty": res.filled_qty,
            "avg_price": res.avg_fill_price, "error": res.error,
            "sleeve": t.sleeve,
        }
        results.append(result_entry)

        if broker_mode != "paper":
            record_execution_attempt(
                execution_attempts, t.ticker, t.side,
                res.status, confirmed, date.today(),
            )

        if not confirmed:
            reason = res.error or f"broker status {res.status} was not a confirmed fill"
            alert(f"order not filled: {t.ticker} {t.side} {t.quantity} -> {reason}", "ERROR")
            alert_trade_failed(t.ticker, t.side, t.quantity, reason)
        else:
            log.info("FILLED %s %s %.4f @ %.4f", t.side, t.ticker, res.filled_qty, res.avg_fill_price or 0)
            fill_notional = abs(res.filled_qty * (res.avg_fill_price or ref_price or 0))
            signed_notional = fill_notional if t.side == "BUY" else -fill_notional
            estimated_position_values[t.ticker] = max(
                0.0, estimated_position_values.get(t.ticker, 0.0) + signed_notional
            )
            # Record cost + slippage
            try:
                cost_record = record_trade_cost(
                    ticker=t.ticker, sleeve=t.sleeve or "", side=t.side,
                    qty=res.filled_qty, fill_price=res.avg_fill_price or 0,
                    nav=current_nav, expected_spread_bps=expected_spread_bps,
                    reference_price=ref_price,
                )
                result_entry["cost_record"] = cost_record
                # Telegram alert for each trade
                alert_trade_executed(
                    ticker=t.ticker, side=t.side, qty=res.filled_qty,
                    fill_price=res.avg_fill_price or 0,
                    cost_gbp=cost_record["total_realized_gbp"],
                    sleeve=t.sleeve or "", nav=current_nav,
                )
                if broker_mode != "paper":
                    from safeguards import record_trade_executed, check_post_trade
                    record_trade_executed(fill_notional, live_nav)
                    for check in check_post_trade(
                        ticker=t.ticker, sleeve=t.sleeve or "", side=t.side,
                        fill_price=res.avg_fill_price or 0,
                        reference_price=ref_price, qty=res.filled_qty,
                        nav=current_nav,
                    ):
                        if not check.passed:
                            alert(f"post-trade safeguard: {t.ticker}: {check.reason}", "ERROR")
            except Exception as e:
                log.warning("failed to record trade cost: %s", e)
        return not unresolved

    # Execute confirmed sells first, then refresh free cash and scale the whole
    # buy basket together. This avoids predictable insufficient-cash rejects.
    sells = [t for t in order_tickets if t.side == "SELL"]
    buys = [t for t in order_tickets if t.side == "BUY"]
    execution_prices={}
    try:
        for t in order_tickets:
            execution_prices[t.ticker]=broker.get_quote(t.ticker).mid_gbp if hasattr(broker,'get_quote') else broker.get_price(t.ticker)
    except ValueError:
        return {'date':today,'status':'quote_unavailable','orders':[]}
    halted=False
    def execute_slices(t):
        remaining=t.quantity
        while remaining>=1e-6:
            if broker_mode=='paper':return execute_and_record(replace(t,quantity=remaining))
            try:
                broker.invalidate_cache();fresh=broker.get_account();q=broker.get_quote(t.ticker)
                from safeguards import SafeguardConfig
                maximum=SafeguardConfig.from_env().max_order_size_pct_nav*fresh.nav/q.mid_gbp
                chunk=int(min(remaining,maximum*.999)*1e6)/1e6
            except Exception:
                return False
            if chunk<1e-6:return True
            if not execute_and_record(replace(t,quantity=chunk)):return False
            remaining-=chunk
        return True
    for t in sells:
        if not execute_slices(t):halted=True;break
    if hasattr(broker,'invalidate_cache'):broker.invalidate_cache()
    post_sell_account=broker.get_account()
    if not halted:
        scaled_buys=scale_buy_tickets_to_cash(buys,post_sell_account.cash,execution_prices,reserve_pct=.02)
        for t in scaled_buys:
            if not execute_slices(t):halted=True;break
    if halted:
        report={'date':today,'status':'execution_halted','orders':results,'signal':signal}
        save_state(report);return report

    final_w = broker_weights(broker)
    tgt_w = {t["sleeve"]: t["weight"] for t in signal["target_weights"]}
    drift = {k: round(final_w.get(k, 0) - tgt_w.get(k, 0), 4) for k in final_w}

    save_state({
        "date": today,
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "signal": signal,
        "orders": results,
        "final_weights": final_w,
        "drift": drift,
        "deployment": dep_info,
    })

    log_file = LOG_DIR / f"{today}.json"
    log_file.write_text(json.dumps({
        "date": today, "signal": signal, "orders": results,
        "final_weights": final_w, "drift": drift, "deployment": dep_info,
    }, indent=2, default=str))

    # Daily summary Telegram alert
    try:
        from costs_alerts import alert_daily_summary
        n_filled = sum(1 for r in results if r.get("confirmed_fill"))
        dep_scale = signal.get("deployment_scale") if isinstance(signal, dict) else None
        amt_add = signal.get("amount_to_add_gbp") if isinstance(signal, dict) else None
        alert_daily_summary(
            status="executed", n_orders=len(results), n_filled=n_filled,
            nav=current_nav, deployment_scale=dep_scale, amount_to_add=amt_add,
        )
    except Exception as e:
        log.debug("daily summary alert failed: %s", e)

    return {
        "status": "executed", "date": today, "signal": signal,
        "orders": results, "final_weights": final_w, "drift": drift,
        "deployment": dep_info,
    }


def _run_multi_account(force, dry_run, today):
    """
    Hybrid ISA + IBKR flow.
    Requires T212_API_KEY env var + IBKR Gateway running on localhost:7496.
    """
    from allocator import hybrid_signal, DEFAULT_T212_ISA, DEFAULT_IBKR
    from broker_ibkr import IBKRAdapter

    # Build brokers
    t212 = make_broker("live")
    ibkr = IBKRAdapter(use_paper=False)  # set True for IBKR paper
    brokers = {"T212_ISA": t212, "IBKR_TAXABLE": ibkr}

    for name, b in brokers.items():
        if not b.health_check():
            alert(f"{name} health_check FAILED — aborting", "ERROR")
            return {"status": "broker_failed", "date": today, "broker": name}

    # Current weights per account (normalised to whole-portfolio NAV)
    total_nav = sum(b.get_account().nav for b in brokers.values())
    prev_weights = {}
    for name, b in brokers.items():
        acct = b.get_account()
        nav_share = acct.nav / total_nav if total_nav > 0 else 0
        w = {k: 0.0 for k in strategy.ISA_TICKERS}
        for p in acct.positions:
            if p.sleeve:
                w[p.sleeve] = w.get(p.sleeve, 0) + p.market_value / total_nav
        w["cash"] = acct.cash / total_nav
        prev_weights[name] = w

    log.info("prev_weights per account:")
    for name, w in prev_weights.items():
        log.info("  %s: %s", name, {k: round(v, 4) for k, v in w.items() if v > 0.001})

    # Get hybrid allocation plan
    plan_data = hybrid_signal(prev_weights=prev_weights)
    plan = plan_data["allocation_plan"]
    sig = plan_data["strategy_signal"]

    log.info("regime=%s conviction=%.2f credit_gate=%s",
             sig["regime"], sig["conviction"], sig["credit_gate_active"])
    log.info("total target weights: %s",
             {k: round(v, 4) for k, v in plan.total_target_weights.items() if v > 0.001})
    log.info("per-account plan:")
    for name, weights in plan.account_target_weights.items():
        log.info("  %s: %s", name, {k: round(v, 4) for k, v in weights.items() if v > 0.001})

    if not plan.trade_tickets:
        log.info("no trades — all deltas within hysteresis bands")
        save_state({"date": today, "ran_at": datetime.now(timezone.utc).isoformat(),
                    "trades": [], "plan": plan_data})
        return {"status": "no_trades", "date": today, "plan": plan_data}

    log.info("trade tickets: %d (est cost: %.2f bps)",
             len(plan.trade_tickets), plan.estimated_total_cost_bps)

    if dry_run:
        log.info("DRY RUN — not placing orders")
        return {"status": "dry_run", "date": today, "plan": plan_data,
                "orders": plan.trade_tickets}

    # Execute per-account, sells first
    results = []
    for ticket in plan.trade_tickets:
        b = brokers[ticket["account"]]
        # Convert weight delta to shares
        acct = b.get_account()
        px = b.get_price(ticket["ticker"])
        if px <= 0:
            log.warning("no price for %s on %s — skipping", ticket["ticker"], ticket["account"])
            continue
        notional = ticket["delta_weight"] * total_nav
        qty = abs(notional / px)
        if qty < 1e-6:
            continue
        t = OrderTicket(
            ticker=ticket["ticker"], side=ticket["side"], quantity=qty,
            order_type="LIMIT", time_in_force="DAY", sleeve=ticket["sleeve"],
        )
        res = b.execute_mid_peg(t) if ticket["broker_mode"] != "t212_live" else b.execute_mid_peg(t)
        confirmed = is_confirmed_fill(res)
        results.append({
            "account": ticket["account"], "ticker": ticket["ticker"],
            "side": ticket["side"], "qty": qty,
            "ok": res.ok, "confirmed_fill": confirmed, "status": res.status,
            "filled_qty": res.filled_qty, "avg_price": res.avg_fill_price,
            "error": res.error, "is_tax_free": ticket["is_tax_free"],
        })
        if not confirmed:
            alert(f"{ticket['account']}: order failed {ticket['ticker']} {ticket['side']} -> {res.error}", "ERROR")
        else:
            log.info("%s FILLED %s %s %.4f @ %.4f (tax-free: %s)",
                     ticket["account"], t.side, t.ticker, res.filled_qty,
                     res.avg_fill_price or 0, ticket["is_tax_free"])

    # Reconcile
    final_w_per_acct = {}
    for name, b in brokers.items():
        acct = b.get_account()
        w = {k: 0.0 for k in strategy.ISA_TICKERS}
        for p in acct.positions:
            if p.sleeve:
                w[p.sleeve] = w.get(p.sleeve, 0) + p.market_value / total_nav
        w["cash"] = acct.cash / total_nav
        final_w_per_acct[name] = w

    save_state({
        "date": today,
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "plan": plan_data,
        "orders": results,
        "final_weights_per_account": final_w_per_acct,
    })

    log_file = LOG_DIR / f"{today}_multi.json"
    log_file.write_text(json.dumps({
        "date": today, "plan": plan_data, "orders": results,
        "final_weights_per_account": final_w_per_acct,
    }, indent=2, default=str))

    log.info("=== multi-account run done — %d orders, %d filled ===",
             len(results), sum(1 for r in results if r["ok"]))

    return {
        "status": "executed", "date": today, "plan": plan_data,
        "orders": results, "final_weights_per_account": final_w_per_acct,
    }


# --------------------------------------------------------------------------- #
# CLI                                                                          #
# --------------------------------------------------------------------------- #
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["paper", "demo", "live"], default="paper",
                   help="paper=in-memory, demo=T212 demo, live=T212 real money")
    p.add_argument("--multi", action="store_true",
                   help="use hybrid ISA + IBKR allocator (requires both brokers)")
    p.add_argument("--deploy-target", type=float, default=None,
                   help="gradual deployment: ramp from current NAV to this target "
                        "over ~90 days. Example: --deploy-target 5000")
    p.add_argument("--execution-mode",
                   choices=["HYBRID", "MID_PEG", "AGGRESSIVE_LIMIT", "PATIENT_LIMIT"],
                   default="HYBRID",
                   help="HYBRID: auto-select per-sleeve (default). "
                        "MID_PEG: never cross spread (may not fill). "
                        "AGGRESSIVE_LIMIT: pay spread for fast fill. "
                        "PATIENT_LIMIT: GTC at bid/ask, may take days.")
    p.add_argument("--force", action="store_true", help="run even if already ran today")
    p.add_argument("--dry-run", action="store_true", help="compute trades but don't place orders")
    p.add_argument("--api-key", default=os.environ.get("T212_API_KEY"),
                   help="T212 API key (defaults to env T212_API_KEY)")
    p.add_argument("--api-secret", default=os.environ.get("T212_API_SECRET"),
                   help="T212 API secret (defaults to env T212_API_SECRET)")
    p.add_argument("--log-level", default="INFO")
    args = p.parse_args()

    logging.basicConfig(
        level=args.log_level,
        format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(LOG_DIR / "runner.log"),
        ],
    )

    # Make --api-secret visible to nested calls that read os.environ
    if args.api_secret:
        os.environ["T212_API_SECRET"] = args.api_secret

    report = run_once(broker_mode=args.mode, force=args.force,
                      dry_run=args.dry_run, api_key=args.api_key,
                      multi_account=args.multi,
                      deploy_target=args.deploy_target,
                      execution_mode=args.execution_mode)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
