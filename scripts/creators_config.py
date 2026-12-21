"""One list of the YouTubers the hub follows. Channel IDs were read from each channel's own page (not guessed).

paid=True: the daily check also runs the paid AI claim extraction (felix and financial-education only).
paid=False: captions are saved and the free scorecard (rules plus transcript sentiment) scores them. No paid calls.
Folder names for the first two are fixed because their archives already exist.
"""
CREATORS = {
 'felix': {'title': 'Felix Prehn', 'handle': 'FelixPrehn', 'id': 'UCJtfma0mE_XrBAD9uakcjfA', 'folder': 'felix-transcript-archive', 'paid': True},
 'financial-education': {'title': 'Financial Education', 'handle': 'FinancialEducation', 'id': 'UCnMn36GT_H0X-w5_ckLtlgQ', 'folder': 'financial-education-transcript-archive', 'paid': True},
 'mr-fired-up-wealth': {'title': 'Mr. FIRED Up Wealth', 'handle': 'FiredUpWealth', 'id': 'UCqqHGGPbhISeKkpEx8676sw', 'paid': False},
 'learn-to-invest': {'title': 'Learn to Invest - Investors Grow', 'handle': 'LearntoInvest', 'id': 'UCSglJMvX-zSgv3PEJIE_inw', 'paid': False},
 'joseph-carlson': {'title': 'Joseph Carlson', 'handle': 'JosephCarlsonShow', 'id': 'UCbta0n8i6Rljh0obO7HzG9A', 'paid': False},
 'ticker-symbol-you': {'title': 'Ticker Symbol: YOU', 'handle': 'TickerSymbolYOU', 'id': 'UC7kCeZ53sli_9XwuQeFxLqw', 'paid': False},
 'chip-stock-investor': {'title': 'Chip Stock Investor', 'handle': 'ChipStockInvestor', 'id': 'UC3aD-gfmHV_MhMmcwyIu1wA', 'paid': False},
 'damien-talks-money': {'title': 'Damien Talks Money', 'handle': 'DamienTalksMoney', 'id': 'UCjPR68IfHV0aY9s6cF5u0uQ', 'paid': False},
 'meet-kevin': {'title': 'Meet Kevin', 'handle': 'MeetKevin', 'id': 'UCUvvj5lwue7PspotMDjk5UA', 'paid': False},
 'andrei-jikh': {'title': 'Andrei Jikh', 'handle': 'AndreiJikh', 'id': 'UCGy7SkBjcIAgTiwkXEtPnYg', 'paid': False},
 'graham-stephan': {'title': 'Graham Stephan', 'handle': 'GrahamStephan', 'id': 'UCV6KDgJskWaEckne5aPA0aQ', 'paid': False},
 'jerry-romine-stocks': {'title': 'Jerry Romine Stocks', 'handle': 'JerryRomineStocks', 'id': 'UCMiJUXvEpHHW5JTnW-ez9EA', 'paid': False},
 'daniel-pronk': {'title': 'Daniel Pronk', 'handle': 'DanielPronk', 'id': 'UCL-F-8nxFtFZ4M3RWkGn6Qw', 'paid': False},
 'the-compounding-investor': {'title': 'The Compounding Investor', 'handle': 'thecompoundinginvestor', 'id': 'UC1RCPO3_VpMfHxQ4iI9QuPQ', 'paid': False},
}
for _slug, _c in CREATORS.items():
    _c.setdefault('folder', _slug + '-transcript-archive')


def channels():
    return {k: {'title': v['title'], 'handle': v['handle'], 'id': v['id']} for k, v in CREATORS.items()}


def archives():
    return {k: v['folder'] for k, v in CREATORS.items()}
