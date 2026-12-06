/* ============================================================
   CURRICULUM DATA — drives the course sidebar, dropdowns, and
   CFA Level tags across every lesson page.
   cfa: "L1" | "L2" | "L1/L2"   (level the material maps to)
   built: true  -> lesson page exists; topics[] populate the dropdown
   ============================================================ */
(function (global) {
  'use strict';

  var CURRICULUM = {

    'derivatives-pricing': {
      title: 'Derivatives Pricing', cfa: 'L2',
      blurb: 'Forwards, futures, options and swaps — priced from no-arbitrage.',
      lessons: [
        { n: '01', title: 'Forward Markets and Contracts', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-01-forward-markets.html',
          topics: [
            { a: 'intro',    t: '1 · Introduction' },
            { a: 'market',   t: '2 · Global forward market' },
            { a: 'types',    t: '3 · Types of forwards' },
            { a: 'daycount', t: 'Day-count conventions' },
            { a: 'generic',  t: '4.1 · Generic valuation' },
            { a: 'equity',   t: '4.2 · Equity forwards' },
            { a: 'fixed',    t: '4.3 · Fixed-income forwards' },
            { a: 'fra',      t: '4.3 · Forward rate agreements' },
            { a: 'currency', t: '4.4 · Currency forwards' },
            { a: 'credit',   t: '5 · Credit risk' }
          ] },
        { n: '02', title: 'Futures Markets and Contracts', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-02-futures-markets.html',
          topics: [
            { a: 'intro',    t: '1 · Introduction' },
            { a: 'margins',  t: '2–3 · Margins & limits' },
            { a: 'delivery', t: '4 · Delivery & settlement' },
            { a: 'exchanges',t: '5 · Futures exchanges' },
            { a: 'types',    t: '6 · Types of futures' },
            { a: 'generic',  t: '7.1 · Cost-of-carry' },
            { a: 'interest', t: '7.2 · Rate & bond futures' },
            { a: 'index',    t: '7.3 · Stock-index futures' },
            { a: 'currency', t: '7.4 · Currency futures' },
            { a: 'role',     t: '8 · Role of futures markets' }
          ] },
        { n: '03', title: 'Option Markets and Contracts', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-03-option-markets.html',
          topics: [
            { a: 'intro',           t: '1–2 · Definitions' },
            { a: 'markets',         t: '3–4 · Markets & types' },
            { a: 'payoffs',         t: '5.1 · Payoff values' },
            { a: 'boundaries',      t: '5.2 · Boundary conditions' },
            { a: 'parity',          t: '5.5 · Put–call parity' },
            { a: 'sensitivities',   t: '5.6 · American & Greeks' },
            { a: 'binomial',        t: '6 · Binomial model' },
            { a: 'bsm',             t: '7 · Black–Scholes–Merton' },
            { a: 'futures-options', t: '8 · Options on futures' }
          ] },
        { n: '04', title: 'Swap Markets and Contracts', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-04-swap-markets.html',
          topics: [
            { a: 'intro',        t: '1 · What a swap is' },
            { a: 'types',        t: '3 · Types of swaps' },
            { a: 'equivalence',  t: '4.1 · Swap equivalences' },
            { a: 'pricing',      t: '4.2 · Pricing rate swaps' },
            { a: 'currency-val', t: '4.2.2 · Currency swaps' },
            { a: 'equity-val',   t: '4.2.3 · Equity swaps' },
            { a: 'variations',   t: '5 · Variations' },
            { a: 'swaptions',    t: '6 · Swaptions' },
            { a: 'credit',       t: '7 · Credit risk' }
          ] },
        { n: '05', title: 'Interest Rate Derivative Instruments', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-05-interest-rate-instruments.html',
          topics: [
            { a: 'intro',       t: '1 · Introduction' },
            { a: 'futures',     t: '2 · IR futures' },
            { a: 'options',     t: '3 · IR options' },
            { a: 'swaps',       t: '4 · IR swaps' },
            { a: 'caps-floors', t: '5 · Caps & floors' },
            { a: 'collar',      t: '5.3 · Collars' }
          ] },
        { n: '06', title: 'Credit Derivatives & CDS', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-06-credit-derivatives.html',
          topics: [
            { a: 'intro',       t: '1–2 · What a CDS is' },
            { a: 'cds-vs-bond', t: '2.1 · CDS vs bond' },
            { a: 'structured',  t: '2.4 · Structured credit' },
            { a: 'strategies',  t: '3 · Credit strategies' }
          ] },
        { n: '07', title: 'Solving the Liquidity Conundrum', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-07-liquidity-conundrum.html',
          topics: [
            { a: 'intro',     t: '1 · Liquidity & Nonbanks' },
            { a: 'conundrum', t: '2 · Solving the Conundrum' },
            { a: 'minsky',    t: '3 · The Minsky Framework' },
            { a: 'subprime',  t: '3.4 · Minsky & Subprime' },
            { a: 'dalio',     t: '4 · Ray Dalio\'s Bubble Indicators' }
          ] },
        { n: '08', title: 'Valuing Bonds with Embedded Options', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-08-embedded-options.html',
          topics: [
            { a: 'benchmarks',   t: '3 · Benchmark Rates & Spreads' },
            { a: 'oas',          t: '3.5 · OAS & Relative Value' },
            { a: 'binomial',     t: '5 · The Binomial Model' },
            { a: 'callable',     t: '6 · Valuing Callable Bonds' },
            { a: 'duration',     t: '6.4 · Effective Duration' },
            { a: 'putable',      t: '7 · Valuing Putable Bonds' },
            { a: 'floaters',     t: '9 · Capped Floaters' },
            { a: 'convertibles', t: '10 · Convertible Bonds' }
          ] },
        { n: '09', title: 'Mortgage-Backed Sector of the Bond Market', cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-09-mortgage-backed.html',
          topics: [
            { a: 'loans',      t: '2 · Residential mortgage loans' },
            { a: 'passthrough',t: '3 · Passthrough securities' },
            { a: 'prepay',     t: '3.4 · Measuring prepayments' },
            { a: 'avglife',    t: '3.5 · Average life & risk' },
            { a: 'cmo',        t: '4 · CMOs & tranches' },
            { a: 'pac',        t: '4.5 · PAC & support' },
            { a: 'strips',     t: '5 · Stripped MBS' },
            { a: 'cmbs',       t: '7 · Commercial MBS' }
          ] },
        { n: '10', title: "Europe's Whole-Loan Sales Market", cfa: 'L2', built: true,
          url: '/courses/derivatives-pricing-10-european-mortgage-market.html',
          topics: [
            { a: 'background', t: '1 · Whole-loan sales market' },
            { a: 'funding',    t: 'Whole-loan vs securitisation' },
            { a: 'mirror',     t: '2 · Will Europe mirror the U.S.?' },
            { a: 'countries',  t: '3 · Prospects by country' },
            { a: 'servicing',  t: '4 · Importance of servicing' }
          ] }
      ]
    },

    'advanced-financial-accounting': {
      title: 'Advanced Financial Accounting', cfa: 'L1',
      blurb: 'Financial reporting and earnings quality — the full CFA Level 1 FRA syllabus.',
      lessons: [
        { n: '01', title: 'Financial Reporting & Analysis: Balance Sheet and Income Statement', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-01-balance-sheet-income-statement.html',
          topics: [
            { a: 'ratios',        t: 'Ratios as tools' },
            { a: 'roe',           t: 'ROE & DuPont' },
            { a: 'profitability', t: 'Profitability analysis' },
            { a: 'opleverage',    t: 'Operating leverage' },
            { a: 'activity',      t: 'Activity ratios' },
            { a: 'liquidity',     t: 'Liquidity ratios' },
            { a: 'solvency',      t: 'Solvency ratios' },
            { a: 'benchmarks',    t: 'Benchmarks & segments' }
          ] },
        { n: '02', title: 'Financial Reporting & Analysis: Cash Flow Statement', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-02-cash-flow-statement.html',
          topics: [
            { a: 'classification', t: 'CFO / CFI / CFF' },
            { a: 'methods',        t: 'Direct vs indirect' },
            { a: 'direct',         t: 'Direct-method CFO' },
            { a: 'indirect',       t: 'Indirect-method CFO' },
            { a: 'cfi-cff',        t: 'CFI & CFF' },
            { a: 'analysis',       t: 'Analysis & life cycle' },
            { a: 'manipulation',   t: 'CFO manipulation' },
            { a: 'fcf',            t: 'Free cash flow' }
          ] },
        { n: '03', title: 'Revenue Recognition', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-03-revenue-recognition.html',
          topics: [
            { a: 'fivesteps',    t: 'The five-step model' },
            { a: 'principal',    t: 'Principal vs agent' },
            { a: 'longterm',     t: 'Long-term contracts' },
            { a: 'receivables',  t: 'Receivables & bad debt' },
            { a: 'earnings-mgmt',t: 'Managing the allowance' },
            { a: 'factoring',    t: 'Factoring & channel stuffing' },
            { a: 'deferred',     t: 'Deferred revenue' }
          ] },
        { n: '04', title: 'Tangible Assets and Inventory', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-04-tangible-assets-inventory.html',
          topics: [
            { a: 'recognition',   t: 'Initial recognition' },
            { a: 'depreciation',  t: 'Depreciation' },
            { a: 'revaluation',   t: 'Revaluation & investment property' },
            { a: 'impairment',    t: 'Impairment' },
            { a: 'derecognition', t: 'Derecognition' },
            { a: 'inv-cost',      t: 'Inventory cost' },
            { a: 'inv-methods',   t: 'FIFO / LIFO / average' },
            { a: 'inv-writedown', t: 'LIFO reserve & write-downs' }
          ] },
        { n: '05', title: 'Financial and Intangible Assets', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-05-financial-intangible-assets.html',
          topics: [
            { a: 'fin-assets',    t: 'Financial assets' },
            { a: 'classification',t: 'Classification & measurement' },
            { a: 'fin-impact',    t: 'Income & equity impact' },
            { a: 'intangibles',   t: 'Intangible assets' },
            { a: 'rd',            t: 'R&D & internal intangibles' },
            { a: 'expensers',     t: 'Expensers vs purchasers' },
            { a: 'goodwill',      t: 'Goodwill' },
            { a: 'gw-impairment', t: 'Goodwill impairment' }
          ] },
        { n: '06', title: 'Liabilities and Provisions', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-06-liabilities-provisions.html',
          topics: [
            { a: 'bonds',            t: 'Bonds & effective interest' },
            { a: 'bond-reporting',   t: 'Reporting & extinguishment' },
            { a: 'leases',           t: 'Leases — IFRS 16' },
            { a: 'lessor',           t: 'Lessor & the evidence' },
            { a: 'pensions',         t: 'Pensions: DB vs DC' },
            { a: 'pension-reporting',t: 'Pension reporting' },
            { a: 'provisions',       t: 'Provisions & contingents' },
            { a: 'environmental',    t: 'Environmental liabilities' }
          ] },
        { n: '07', title: 'Deferred Tax', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-07-deferred-tax.html',
          topics: [
            { a: 'basics',      t: 'Tax expense vs tax paid' },
            { a: 'dtl',         t: 'Deferred tax liability' },
            { a: 'dta',         t: 'Deferred tax asset' },
            { a: 'types',       t: 'Difference types' },
            { a: 'recognition', t: 'Recognition & allowances' },
            { a: 'rates',       t: 'Tax-rate changes' },
            { a: 'effective',   t: 'Statutory vs effective' },
            { a: 'equity',      t: 'Deferred tax in equity' }
          ] },
        { n: '08', title: 'Shareholders’ Capital and Employee Compensation', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-08-shareholders-capital-compensation.html',
          topics: [
            { a: 'equity',       t: 'Share capital & equity' },
            { a: 'oci',          t: 'OCI & accounting changes' },
            { a: 'dividends',    t: 'Dividends & treasury shares' },
            { a: 'eps-basic',    t: 'Basic EPS' },
            { a: 'eps-diluted',  t: 'Diluted EPS' },
            { a: 'sbc',          t: 'Share-based compensation' },
            { a: 'sbc-debate',   t: 'The SBC debate' },
            { a: 'cash-settled', t: 'Cash-settled awards' }
          ] },
        { n: '09', title: 'Business Combinations and Investments in Associates', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-09-business-combinations.html',
          topics: [
            { a: 'relationships',   t: 'Group relationships' },
            { a: 'control-interest',t: 'Control vs interest' },
            { a: 'consolidation',   t: 'Full consolidation' },
            { a: 'goodwill-mi',     t: 'Goodwill & minorities' },
            { a: 'equity-method',   t: 'The equity method' },
            { a: 'comparison',      t: 'Method comparison' },
            { a: 'gw-asset',        t: 'Is goodwill an asset?' },
            { a: 'ma',              t: 'Does M&A create value?' }
          ] },
        { n: '10', title: 'Financial Reporting and Earnings Quality', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-10-earnings-quality.html',
          topics: [
            { a: 'setters',      t: 'Setters & regulators' },
            { a: 'framework',    t: 'The IFRS framework' },
            { a: 'conservatism', t: 'Conservatism' },
            { a: 'quality',      t: 'Reporting vs earnings quality' },
            { a: 'choices',      t: 'Aggressive & conservative' },
            { a: 'cfo',          t: 'The CFO/earnings test' },
            { a: 'nongaap',      t: 'Non-GAAP earnings' }
          ] },
        { n: '11', title: 'From Financial Reporting to ESG Reporting', cfa: 'L1', built: true,
          url: '/courses/advanced-financial-accounting-11-esg-reporting.html',
          topics: [
            { a: 'demand', t: 'Why investors want ESG' },
            { a: 'issb',   t: 'The ISSB' },
            { a: 's1',     t: 'IFRS S1' },
            { a: 's2',     t: 'IFRS S2 — climate' },
            { a: 'ghg',    t: 'Scope 1/2/3 emissions' },
            { a: 'csrd',   t: 'CSRD & double materiality' }
          ] }
      ]
    },

    'portfolio-management': {
      title: 'Portfolio Management', cfa: 'L1',
      blurb: 'Mean-variance optimisation, CAPM, factor models, and performance.',
      lessons: [
        { n: '01', title: 'Portfolio Risk and Return', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-01-risk-and-return.html',
          topics: [
            { a: 'mean-var',      t: 'Return, risk & utility' },
            { a: 'cal',           t: 'Capital allocation line' },
            { a: 'optimal-y',     t: 'Optimal risky/riskfree split' },
            { a: 'two-risky',     t: 'Two risky assets' },
            { a: 'frontier',      t: 'The efficient frontier' },
            { a: 'optimal-risky', t: 'The optimal risky portfolio' },
            { a: 'mutual-fund',   t: 'The mutual-fund theorem' },
            { a: 'practical',     t: 'Practical issues' }
          ] },
        { n: '02', title: 'CAPM and Performance Evaluation', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-02-capm-performance.html',
          topics: [
            { a: 'equilibrium',     t: 'Equilibrium & market portfolio' },
            { a: 'cml',             t: 'Capital market line' },
            { a: 'capm',            t: 'The CAPM & beta' },
            { a: 'sml',             t: 'Security market line' },
            { a: 'sim',             t: 'The single-index model' },
            { a: 'diversification', t: 'Diversification' },
            { a: 'measures',        t: 'Performance measures' },
            { a: 'which',           t: 'Which measure to use' }
          ] },
        { n: '03', title: 'Factor Models, APT and Factor Investing', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-03-factor-models-apt.html',
          topics: [
            { a: 'factor-model', t: 'Factor models' },
            { a: 'arbitrage',    t: 'Arbitrage & APT' },
            { a: 'apt',          t: 'The APT equation' },
            { a: 'capm-apt',     t: 'CAPM vs APT' },
            { a: 'fama-french',  t: 'Fama-French 3-factor' },
            { a: 'smart-beta',   t: 'Factor investing' },
            { a: 'attribution',  t: 'Style & attribution' },
            { a: 'buffett',      t: 'Buffett’s alpha' }
          ] },
        { n: '04', title: 'Portfolio Risk Management', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-04-risk-management.html',
          topics: [
            { a: 'types',      t: 'Types of risk' },
            { a: 'var',        t: 'Value at risk' },
            { a: 'historical', t: 'Historical simulation' },
            { a: 'parametric', t: 'Parametric method' },
            { a: 'sim-var',    t: 'VaR under a factor model' },
            { a: 'fat-tails',  t: 'Beyond normal' },
            { a: 'backtest',   t: 'Backtesting' },
            { a: 'es',         t: 'Expected shortfall & control' }
          ] },
        { n: '05', title: 'Active Portfolio Management', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-05-active-management.html',
          topics: [
            { a: 'active-return',   t: 'Active return & weights' },
            { a: 'decomposition',   t: 'Allocation vs selection' },
            { a: 'info-ratio',      t: 'Information ratio' },
            { a: 'optimal-risk',    t: 'Optimal active risk' },
            { a: 'treynor-black',   t: 'Treynor-Black model' },
            { a: 'grinold',         t: 'Grinold’s rule' },
            { a: 'fundamental-law', t: 'The fundamental law' }
          ] },
        { n: '06', title: 'International Portfolio Management', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-06-international.html',
          topics: [
            { a: 'diversification', t: 'International diversification' },
            { a: 'home-bias',       t: 'Home bias' },
            { a: 'exchange-rates',  t: 'Exchange rates' },
            { a: 'cross-rate',      t: 'Cross rates & arbitrage' },
            { a: 'foreign-return',  t: 'Foreign asset return' },
            { a: 'forward',         t: 'Forwards & covered parity' },
            { a: 'carry',           t: 'Carry trade & uncovered parity' }
          ] },
        { n: '07', title: 'Applied Portfolio Management', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-07-applied.html',
          topics: [
            { a: 'ips',            t: 'The IPS' },
            { a: 'return-obj',     t: 'Return objectives' },
            { a: 'risk-obj',       t: 'Risk objectives' },
            { a: 'tolerance',      t: 'Risk tolerance' },
            { a: 'constraints',    t: 'Constraints' },
            { a: 'investor-types', t: 'Types of investors' },
            { a: 'case',           t: 'Case study' }
          ] },
        { n: '08', title: 'Electronic Markets, Trade Execution and Technology', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-08-electronic-markets.html',
          topics: [
            { a: 'lob',          t: 'Limit order book' },
            { a: 'market-order', t: 'Market orders' },
            { a: 'limit-order',  t: 'Limit orders' },
            { a: 'vwap',         t: 'VWAP & TWAP' },
            { a: 'algos',        t: 'Execution algorithms' },
            { a: 'hft',          t: 'High-frequency trading' },
            { a: 'bigdata',      t: 'Big data & machine learning' }
          ] },
        { n: '09', title: 'Revision', cfa: 'L1', built: true,
          url: '/courses/portfolio-management-09-revision.html',
          topics: [
            { a: 'risk-return',   t: 'Risk & return' },
            { a: 'capm',          t: 'CAPM & performance' },
            { a: 'factors',       t: 'Factor models & APT' },
            { a: 'var',           t: 'Value at risk' },
            { a: 'active',        t: 'Active management' },
            { a: 'international',  t: 'International' },
            { a: 'applied',       t: 'IPS & objectives' },
            { a: 'execution',     t: 'Execution' }
          ] }
      ]
    },

    'equity-analysis': {
      title: 'Equity Analysis', cfa: 'L1',
      blurb: 'Valuing companies — DCF, multiples, residual income and forecasting.',
      lessons: [
        { n: '01', title: 'Foundations of Value and the Dividend Discount Model', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-01-foundations-ddm.html',
          topics: [
            { a: 'foundation',    t: 'The foundation of value' },
            { a: 'ddm',           t: 'The dividend discount model' },
            { a: 'gordon',        t: 'Gordon growth model' },
            { a: 'cost-capital',  t: 'Cost of capital & implied returns' },
            { a: 'discount-rate', t: 'The discount rate' },
            { a: 'mean-returns',  t: 'Geometric vs arithmetic' },
            { a: 'multistage',    t: 'Multi-stage & H-model' }
          ] },
        { n: '02', title: 'Discounted Cash Flow Models and the Cost of Capital', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-02-dcf-cost-of-capital.html',
          topics: [
            { a: 'reformat',    t: 'Reformatting the balance sheet' },
            { a: 'fcff',        t: 'FCFF, FCFE & FCFD' },
            { a: 'dcf',         t: 'DCF: firm vs equity' },
            { a: 'wacc',        t: 'WACC & its circularity' },
            { a: 'unlevered',   t: 'Unlevered cost of capital' },
            { a: 'apv',         t: 'The APV model' },
            { a: 'debt-policy', t: 'PDMP vs ADMP' }
          ] },
        { n: '03', title: 'Residual Income Valuation and Value Drivers', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-03-fcf-residual-income.html',
          topics: [
            { a: 'motivation',      t: 'Why earnings-based models' },
            { a: 'rivm',            t: 'The residual income model' },
            { a: 'economic-profit', t: 'Firm-level economic profit' },
            { a: 'fcf-link',        t: 'FCF ↔ economic profit' },
            { a: 'steady-state',    t: 'Steady state & growth' },
            { a: 'pe',              t: 'The P/E relationship' },
            { a: 'value-drivers',   t: 'Value drivers & Rappaport' }
          ] },
        { n: '04', title: 'Abnormal Earnings Growth and Model Reconciliation', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-04-value-drivers.html',
          topics: [
            { a: 'aeg',            t: 'The AEG model' },
            { a: 'aeg-value',      t: 'AEG valuation' },
            { a: 'ri-vs-aeg',      t: 'RI vs AEG' },
            { a: 'accounting',     t: 'Accounting effects' },
            { a: 'reconciliation', t: 'Why models disagree' },
            { a: 'growth-errors',  t: 'Growth-timing errors' },
            { a: 'consistency',    t: 'WACC & dirty surplus' }
          ] },
        { n: '05', title: 'Reconciliation of Valuation Models', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-05-reconciliation.html',
          topics: [
            { a: 'one-value', t: 'One value, four routes' },
            { a: 'example', t: 'A worked reconciliation' },
            { a: 'where-value-sits', t: 'Where each model puts the value' },
            { a: 'disagree', t: 'Why models disagree' },
            { a: 'process', t: 'A reconciliation routine' }
          ] },
        { n: '06', title: 'Forecasting and Business Environment Analysis', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-06-forecasting.html',
          topics: [
            { a: 'from-strategy', t: 'From strategy to numbers' },
            { a: 'accounting', t: 'Accounting analysis' },
            { a: 'drivers', t: 'The forecasting drivers' },
            { a: 'fade', t: 'Competitive advantage fades' },
            { a: 'scenarios', t: 'Scenarios and sanity checks' }
          ] },
        { n: '07', title: 'The Ohlson Model and Forward Earnings Growth', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-07-ohlson.html',
          topics: [
            { a: 'ohlson', t: 'The Ohlson model' },
            { a: 'forward', t: 'Forward earnings growth' },
            { a: 'sensitivity', t: 'Sensitivity and a special case' }
          ] },
        { n: '08', title: 'The Discount Rate and Implied Cost of Equity Capital', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-08-discount-rate.html',
          topics: [
            { a: 'why', t: 'Why the discount rate matters' },
            { a: 'capm', t: 'The CAPM and its inputs' },
            { a: 'factors', t: 'Factor models' },
            { a: 'implied', t: 'Implied cost of equity' },
            { a: 'compare', t: 'Comparing estimates' }
          ] },
        { n: '09', title: 'Fundamental Valuation and Market Multiples', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-09-multiples.html',
          topics: [
            { a: 'why', t: 'What a multiple is' },
            { a: 'justified', t: 'Deriving multiples from fundamentals' },
            { a: 'comps', t: 'The comparable-firm method' },
            { a: 'enterprise', t: 'Enterprise multiples' },
            { a: 'choose', t: 'Choosing the right multiple' }
          ] },
        { n: '10', title: 'Revision', cfa: 'L1', built: true,
          url: '/courses/equity-analysis-10-revision.html',
          topics: [
            { a: 'sheet', t: 'Formula sheet' },
            { a: 'choose', t: 'Which model to use' },
            { a: 'errors', t: 'Common errors' },
            { a: 'problems', t: 'Mixed problems' },
            { a: 'map', t: 'How the course fits together' }
          ] }
      ]
    },

    'risk-management': {
      title: "Financial Institutions' Risk Management", cfa: 'L1',
      blurb: 'Credit, rate, market, liquidity and off-balance-sheet risk; capital & regulation.',
      lessons: [
        { n: '01', title: 'Introduction to FI Risk Management', cfa: 'L1', built: true,
          url: '/courses/rk-01-introduction.html',
          topics: [
            { a: 'role', t: 'What FIs do' },
            { a: 'leverage', t: 'Leverage' },
            { a: 'taxonomy', t: 'The main risks' },
            { a: 'process', t: 'The process' },
            { a: 'regulation', t: 'Why regulation exists' }
          ] },
        { n: '02', title: 'Credit Risk', cfa: 'L1', built: true,
          url: '/courses/rk-02-credit-risk.html',
          topics: [
            { a: 'def', t: 'What credit risk is' },
            { a: 'el', t: 'Expected and unexpected loss' },
            { a: 'merton', t: 'The Merton model' },
            { a: 'score', t: 'Scoring and ratings' },
            { a: 'spread', t: 'What spreads say' },
            { a: 'mitigate', t: 'Managing credit risk' }
          ] },
        { n: '03', title: 'Interest Rate Risk', cfa: 'L1', built: true,
          url: '/courses/rk-03-interest-rate-risk.html',
          topics: [
            { a: 'source', t: 'Where it comes from' },
            { a: 'gap', t: 'The repricing gap' },
            { a: 'duration', t: 'The duration gap' },
            { a: 'manage', t: 'Managing the risk' }
          ] },
        { n: '04', title: 'Market Risk', cfa: 'L1', built: true,
          url: '/courses/rk-04-market-risk.html',
          topics: [
            { a: 'tb', t: 'The trading book' },
            { a: 'var', t: 'Value at risk' },
            { a: 'es', t: 'Expected shortfall' },
            { a: 'back', t: 'Backtesting' },
            { a: 'stress', t: 'Stress testing' }
          ] },
        { n: '05', title: 'Liability and Liquidity Management', cfa: 'L1', built: true,
          url: '/courses/rk-05-liquidity.html',
          topics: [
            { a: 'two', t: 'Two kinds of liquidity risk' },
            { a: 'run', t: 'The logic of a run' },
            { a: 'lcr', t: 'The LCR' },
            { a: 'nsfr', t: 'The NSFR' },
            { a: 'manage', t: 'Managing liquidity' }
          ] },
        { n: '06', title: 'Capital Adequacy and Regulation', cfa: 'L1', built: true,
          url: '/courses/rk-06-capital-regulation.html',
          topics: [
            { a: 'why', t: 'Why capital' },
            { a: 'basel', t: 'Basel I, II and III' },
            { a: 'stack', t: 'The capital stack' },
            { a: 'rwa', t: 'Computing RWA' },
            { a: 'leverage', t: 'The leverage ratio' },
            { a: 'stress', t: 'Stress testing' },
            { a: 'resolution', t: 'Resolution' }
          ] },
        { n: '07', title: 'Off-Balance-Sheet Risk', cfa: 'L1', built: true,
          url: '/courses/rk-07-off-balance-sheet.html',
          topics: [
            { a: 'what', t: 'What is off the balance sheet' },
            { a: 'commit', t: 'Commitments and guarantees' },
            { a: 'ccr', t: 'Derivatives and CCR' },
            { a: 'sec', t: 'Securitisation' },
            { a: 'manage', t: 'Managing OBS risk' }
          ] },
        { n: '08', title: 'Integrated Risk Management', cfa: 'L1', built: true,
          url: '/courses/rk-08-integrated-risk.html',
          topics: [
            { a: 'why', t: 'Why integrate' },
            { a: 'appetite', t: 'Risk appetite' },
            { a: 'aggregate', t: 'Aggregation' },
            { a: 'raroc', t: 'RAROC' },
            { a: 'stress', t: 'Integrated stress testing' },
            { a: 'model', t: 'Model and operational risk' }
          ] },
        { n: '09', title: 'Climate Risk and Technology Innovation', cfa: 'L1', built: true,
          url: '/courses/rk-09-climate-technology.html',
          topics: [
            { a: 'climate', t: 'Climate-related risk' },
            { a: 'scenario', t: 'Scenario analysis' },
            { a: 'measure', t: 'Measurement and disclosure' },
            { a: 'tech', t: 'Technology and resilience' }
          ] }
      ]
    },

    'quantitative-research-methods': {
      title: 'Quantitative Research Methods', cfa: 'L1',
      blurb: 'Inference, OLS regression, binary-choice models and model accuracy.',
      lessons: [
        { n: '01', title: 'Foundations of Quantitative Methods', cfa: 'L1', built: true,
          url: '/courses/qrm-01-foundations.html',
          topics: [
            { a: 'data', t: 'Types of data' },
            { a: 'returns', t: 'Returns' },
            { a: 'describe', t: 'Describing a distribution' },
            { a: 'fat', t: 'Fat tails' },
            { a: 'correlation', t: 'Correlation and causation' }
          ] },
        { n: '02', title: 'Inference and Hypothesis Testing', cfa: 'L1', built: true,
          url: '/courses/qrm-02-inference.html',
          topics: [
            { a: 'sampling', t: 'Samples and the standard error' },
            { a: 'ci', t: 'Confidence intervals' },
            { a: 'test', t: 'Hypothesis testing' },
            { a: 'errors', t: 'Errors, size and power' },
            { a: 'multiple', t: 'Testing many things' },
            { a: 'nonparam', t: 'Non-parametric tests' }
          ] },
        { n: '03', title: 'OLS Regression', cfa: 'L1', built: true,
          url: '/courses/qrm-03-ols.html',
          topics: [
            { a: 'model', t: 'The linear model' },
            { a: 'estimation', t: 'Ordinary least squares' },
            { a: 'example', t: 'A worked regression' },
            { a: 'fit', t: 'Measuring fit' },
            { a: 'inference', t: 'Inference on coefficients' },
            { a: 'assumptions', t: 'Gauss-Markov assumptions' }
          ] },
        { n: '04', title: 'OLS Regression (Part 2)', cfa: 'L1', built: true,
          url: '/courses/qrm-04-ols-2.html',
          topics: [
            { a: 'multi', t: 'Multiple regression' },
            { a: 'ovb', t: 'Omitted variables' },
            { a: 'endog', t: 'Endogeneity' },
            { a: 'collinearity', t: 'Multicollinearity' },
            { a: 'hetero', t: 'Heteroskedasticity' },
            { a: 'auto', t: 'Autocorrelation' },
            { a: 'spurious', t: 'Spurious regression' }
          ] },
        { n: '05', title: 'Binary Choice Models', cfa: 'L1', built: true,
          url: '/courses/qrm-05-binary-choice.html',
          topics: [
            { a: 'why', t: 'Binary outcomes' },
            { a: 'lpm', t: 'The linear probability model' },
            { a: 'logit', t: 'Logit and probit' },
            { a: 'mle', t: 'Maximum likelihood' },
            { a: 'interp', t: 'Interpreting coefficients' },
            { a: 'eval', t: 'Evaluating the model' }
          ] },
        { n: '06', title: 'Testing and Model Accuracy', cfa: 'L1', built: true,
          url: '/courses/qrm-06-model-accuracy.html',
          topics: [
            { a: 'insample', t: 'In-sample is not accuracy' },
            { a: 'overfit', t: 'Overfitting, demonstrated' },
            { a: 'select', t: 'Choosing a model' },
            { a: 'nested', t: 'Testing nested models' },
            { a: 'metrics', t: 'Accuracy measures' },
            { a: 'snooping', t: 'Data snooping' }
          ] },
        { n: '07', title: 'Data Collection', cfa: 'L1', built: true,
          url: '/courses/qrm-07-data-collection.html',
          topics: [
            { a: 'why', t: 'The data decide' },
            { a: 'sources', t: 'Sources of data' },
            { a: 'sampling', t: 'Sampling and its biases' },
            { a: 'clean', t: 'Cleaning' },
            { a: 'repro', t: 'Reproducibility' },
            { a: 'ethics', t: 'Legal and ethical use' },
            { a: 'checklist', t: 'Checklist' }
          ] }
      ]
    }

  };

  global.CURRICULUM = CURRICULUM;
})(window);
