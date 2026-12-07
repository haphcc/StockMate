import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/config/app_config.dart';
import '../../../core/network/stockmate_api.dart';
import '../../../data/models/market_overview_model.dart';
import '../../../data/models/stock_model.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/live_clock_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../../providers/app_providers.dart';
import '../data/market_fixtures.dart';
import '../widgets/market_components.dart';

class StockDetailScreen extends ConsumerStatefulWidget {
  const StockDetailScreen({super.key, required this.symbol});
  final String symbol;
  @override
  ConsumerState<StockDetailScreen> createState() => _StockDetailScreenState();
}

class _StockDetailScreenState extends ConsumerState<StockDetailScreen> {
  String _range = '1M';
  bool _saved = false;
  StockModel? _stock;
  StockOrderBookModel? _orderBook;
  final _api = StockmateApi();
  List<Map<String, dynamic>> _candles = [];
  String? _chartError;
  bool _loading = true;
  String? _error;
  Timer? _liveTimer;
  bool _refreshingQuote = false;
  bool _refreshingOrderBook = false;
  bool _refreshingCandles = false;
  int _liveTickCount = 0;
  int? _selectedCandleIndex;
  int? _hoveredCandleIndex;

  @override
  void initState() {
    super.initState();
    _loadStock();
    _loadOrderBook();
    _loadCandles();
    _loadSavedState();
    _liveTimer = Timer.periodic(
      const Duration(seconds: 2),
      (_) => _onLiveTick(),
    );
  }

  Future<void> _onLiveTick() async {
    _liveTickCount++;
    await Future.wait([
      _loadStock(silent: true),
      _loadOrderBook(silent: true),
    ]);
    // Periodically re-sync full OHLCV candles from server while viewing.
    if (_liveTickCount % 3 == 0) {
      await _loadCandles(silent: true);
    }
  }

  @override
  void dispose() {
    _liveTimer?.cancel();
    super.dispose();
  }

  Future<void> _loadSavedState() async {
    if (AppConfig.useMock) return;
    try {
      final entries = await _api.watchlist();
      final saved = entries.any(
        (entry) =>
            (entry['stock'] as Map)['stock_symbol'] ==
            widget.symbol.toUpperCase(),
      );
      if (mounted) setState(() => _saved = saved);
    } catch (_) {
      // Quote/chart remain usable if watchlist lookup is temporarily unavailable.
    }
  }

  Future<void> _toggleSaved() async {
    final next = !_saved;
    try {
      if (!AppConfig.useMock) {
        if (next) {
          await _api.addWatch(widget.symbol);
        } else {
          await _api.removeWatch(widget.symbol);
        }
      }
      if (mounted) setState(() => _saved = next);
    } catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Không cập nhật được danh sách theo dõi: $error'),
          ),
        );
      }
    }
  }

  Future<void> _loadCandles({bool silent = false}) async {
    if (AppConfig.useMock || _refreshingCandles) return;
    _refreshingCandles = true;
    try {
      final rows = await _api.chart(widget.symbol, _range);
      if (mounted) {
        setState(() {
          if (rows.isNotEmpty || !silent) {
            _candles = List<Map<String, dynamic>>.from(rows);
            _chartError = rows.isEmpty
                ? 'Chưa có dữ liệu nến cho khoảng này.'
                : null;
          }
        });
      }
    } catch (_) {
      if (mounted && !silent) {
        setState(() {
          _candles = [];
          _chartError = 'Không tải được dữ liệu nến.';
        });
      }
    } finally {
      _refreshingCandles = false;
    }
  }

  List<Map<String, dynamic>> _applyLiveQuoteToLatestCandle(
    List<Map<String, dynamic>> currentCandles,
    StockModel stock,
  ) {
    if (currentCandles.isEmpty || stock.currentPrice <= 0) {
      return currentCandles;
    }
    final next = currentCandles
        .map((row) => Map<String, dynamic>.from(row))
        .toList();
    final last = next.last;
    final price = stock.currentPrice.toDouble();
    final prevHigh = double.tryParse('${last['highest_price']}') ?? price;
    final prevLow = double.tryParse('${last['lowest_price']}') ?? price;
    last['close_price'] = price.toStringAsFixed(2);
    last['highest_price'] = math.max(prevHigh, price).toStringAsFixed(2);
    last['lowest_price'] = math.min(prevLow, price).toStringAsFixed(2);
    if (stock.totalVolume > 0) {
      last['trading_volume'] = stock.totalVolume;
    }
    return next;
  }

  Future<void> _loadOrderBook({bool silent = false}) async {
    if (AppConfig.useMock || _refreshingOrderBook) return;
    _refreshingOrderBook = true;
    try {
      final raw = await _api.orderBook(widget.symbol);
      final parsed = StockOrderBookModel.fromJson(raw);
      if (mounted) {
        setState(() => _orderBook = parsed);
      }
    } catch (_) {
      // Keep previous order book if transient error occurs.
    } finally {
      _refreshingOrderBook = false;
    }
  }

  Future<void> _loadStock({bool silent = false}) async {
    if (_refreshingQuote) return;
    _refreshingQuote = true;
    try {
      final stock = AppConfig.useMock
          ? stockFor(widget.symbol)
          : StockModel.fromJson(await _api.stock(widget.symbol));
      if (mounted) {
        setState(() {
          _stock = stock;
          _candles = _applyLiveQuoteToLatestCandle(_candles, stock);
          _loading = false;
          _error = null;
        });
      }
    } catch (error) {
      if (mounted && !silent) {
        setState(() {
          _loading = false;
          _error = error.toString();
        });
      }
    } finally {
      _refreshingQuote = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = ref.watch(l10nProvider);
    final stock = _stock;
    if (_loading) {
      return const Scaffold(
        backgroundColor: AppColors.darkBackground,
        body: Center(child: CircularProgressIndicator()),
      );
    }
    if (stock == null) {
      return Scaffold(
        backgroundColor: AppColors.darkBackground,
        body: Center(
          child: Text(
            'Không tải được mã ${widget.symbol}: $_error',
            style: const TextStyle(color: Colors.white),
          ),
        ),
      );
    }
    final up = stock.changeAmount >= 0;
    final color = up ? AppColors.priceUp : AppColors.priceDown;
    return Scaffold(
      backgroundColor: AppColors.darkBackground,
      body: SafeArea(
        child: CustomScrollView(
          slivers: [
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(20, 12, 16, 0),
                child: Row(
                  children: [
                    IconButton(
                      onPressed: () => context.pop(),
                      icon: const Icon(
                        Icons.arrow_back_rounded,
                        color: Colors.white,
                      ),
                      style: IconButton.styleFrom(
                        backgroundColor: AppColors.darkCard,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${stock.symbol}  ·  ${stock.exchange}',
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 17,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            stock.companyName,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: AppColors.darkTextSecondary,
                              fontSize: 11,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Semantics(
                      identifier: 'stock_detail_watchlist_btn',
                      button: true,
                      child: IconButton(
                        tooltip: 'Watchlist',
                        onPressed: _toggleSaved,
                        icon: Icon(
                          _saved
                              ? Icons.bookmark_rounded
                              : Icons.bookmark_border_rounded,
                          color: _saved ? AppColors.primary : Colors.white,
                        ),
                        style: IconButton.styleFrom(
                          backgroundColor: AppColors.darkCard,
                        ),
                      ),
                    ),
                    IconButton(
                      onPressed: () =>
                          context.push('/home/overview/notifications'),
                      icon: const Icon(
                        Icons.notifications_none_rounded,
                        color: Colors.white,
                      ),
                      style: IconButton.styleFrom(
                        backgroundColor: AppColors.darkCard,
                      ),
                    ),
                  ],
                ),
              ),
            ),
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(20, 24, 20, 24),
              sliver: SliverList.list(
                children: [
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        formatBoardPrice(stock.currentPrice),
                        style: TextStyle(
                          color: color,
                          fontSize: 37,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -1.5,
                          fontFeatures: const [FontFeature.tabularFigures()],
                        ),
                      ),
                      const Padding(
                        padding: EdgeInsets.only(left: 6, bottom: 8),
                        child: Text(
                          '× 1.000 ₫',
                          style: TextStyle(
                            color: AppColors.darkTextMuted,
                            fontSize: 11,
                          ),
                        ),
                      ),
                      const Spacer(),
                      const Padding(
                        padding: EdgeInsets.only(bottom: 8),
                        child: LiveClockBadge(
                          showPillBackground: false,
                          fontSize: 11,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${stock.changeAmount > 0 ? '+' : ''}${(stock.changeAmount / 1000).toStringAsFixed(1)}  (${stock.changePercent > 0 ? '+' : ''}${stock.changePercent.toStringAsFixed(2)}%)',
                    style: TextStyle(
                      color: color,
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 24),
                  _chartSection(stock, l10n),
                  const SizedBox(height: 20),
                  SectionTitle(l10n.tradeInfoTitle),
                  const SizedBox(height: 10),
                  MarketPanel(
                    child: Column(
                      children: [
                        _priceLine(
                          l10n.openPrice,
                          formatBoardPrice(stock.referencePrice),
                          AppColors.priceRef,
                        ),
                        _priceLine(
                          l10n.highPrice,
                          formatBoardPrice(stock.ceilingPrice),
                          AppColors.priceCeiling,
                        ),
                        _priceLine(
                          l10n.lowPrice,
                          formatBoardPrice(stock.floorPrice),
                          AppColors.priceFloor,
                        ),
                        _priceLine(
                          l10n.volumeLabel,
                          formatVolume(stock.totalVolume),
                          Colors.white,
                          last: true,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 20),
                  SectionTitle(l10n.sessionPricesTitle),
                  const SizedBox(height: 10),
                  _buildMarketDepth(context, stock, l10n),
                  const SizedBox(height: 110),
                ],
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 10, 20, 12),
          child: Row(
            children: [
              Expanded(
                child: Semantics(
                  identifier: 'stock_detail_sell_btn',
                  button: true,
                  child: OutlinedButton(
                    onPressed: () => context.go(
                      '/home/trade?symbol=${stock.symbol}&side=SELL',
                    ),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppColors.priceDown,
                      side: const BorderSide(color: AppColors.priceDown),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                    ),
                    child: Text(l10n.orderSell),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 2,
                child: Semantics(
                  identifier: 'stock_detail_buy_btn',
                  button: true,
                  child: FilledButton.icon(
                    onPressed: () =>
                        context.go('/home/trade?symbol=${stock.symbol}&side=BUY'),
                    icon: const Icon(Icons.add_rounded, size: 18),
                    label: Text(l10n.actionTradeBuy),
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.primary,
                      foregroundColor: const Color(0xFF06251C),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      textStyle: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _chartSection(StockModel stock, AppLocalizations l10n) {
    String dateAt(double fraction) {
      if (_candles.isEmpty) return '—';
      final index = ((_candles.length - 1) * fraction).round();
      final date = DateTime.tryParse('${_candles[index]['recorded_date']}');
      return date == null ? '' : '${date.day}/${date.month}';
    }

    return MarketPanel(
      padding: const EdgeInsets.fromLTRB(14, 14, 12, 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(
                l10n.candleChartTitle,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const Spacer(),
              const LiveClockBadge(fontSize: 10.5),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: ['1M', '3M', '6M']
                .map(
                  (range) => Padding(
                    padding: const EdgeInsets.only(right: 7),
                    child: Semantics(
                      identifier: 'chart_range_$range',
                      button: true,
                      child: FilterChipPill(
                        label: range,
                        selected: _range == range,
                        onTap: () {
                          setState(() {
                            _range = range;
                            _selectedCandleIndex = null;
                            _hoveredCandleIndex = null;
                          });
                          _loadCandles();
                        },
                      ),
                    ),
                  ),
                )
                .toList(),
          ),
          const SizedBox(height: 10),
          _buildCandleInspectorBar(l10n),
          const SizedBox(height: 8),
          SizedBox(
            height: 195,
            width: double.infinity,
            child: LayoutBuilder(
              builder: (context, constraints) {
                final activeIdx = _activeCandleIndex();
                int? indexAt(double dx) {
                  if (_candles.isEmpty || constraints.maxWidth <= 0) return null;
                  return ((dx / constraints.maxWidth) * _candles.length)
                      .floor()
                      .clamp(0, _candles.length - 1);
                }

                return MouseRegion(
                  cursor: _candles.isNotEmpty
                      ? SystemMouseCursors.click
                      : SystemMouseCursors.basic,
                  onHover: (event) {
                    final idx = indexAt(event.localPosition.dx);
                    if (idx != _hoveredCandleIndex) {
                      setState(() => _hoveredCandleIndex = idx);
                    }
                  },
                  onExit: (_) {
                    if (_hoveredCandleIndex != null) {
                      setState(() => _hoveredCandleIndex = null);
                    }
                  },
                  child: GestureDetector(
                    behavior: HitTestBehavior.opaque,
                    onTapDown: (details) {
                      final idx = indexAt(details.localPosition.dx);
                      if (idx == null) return;
                      setState(() {
                        _selectedCandleIndex =
                            _selectedCandleIndex == idx ? null : idx;
                      });
                    },
                    onHorizontalDragUpdate: (details) {
                      final idx = indexAt(details.localPosition.dx);
                      if (idx != null && idx != _selectedCandleIndex) {
                        setState(() => _selectedCandleIndex = idx);
                      }
                    },
                    child: CustomPaint(
                      painter: _CandlesPainter(
                        seed: widget.symbol.hashCode,
                        positive: stock.changeAmount >= 0,
                        candles: _candles,
                        preview: AppConfig.useMock || _candles.isEmpty,
                        selectedIndex: activeIdx,
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
          if (_chartError != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                _chartError!,
                style: const TextStyle(
                  color: AppColors.darkTextMuted,
                  fontSize: 10,
                ),
              ),
            ),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [0.0, 0.5, 1.0].map((fraction) {
              if (fraction == 1.0) {
                final now = DateTime.now();
                final hh = now.hour.toString().padLeft(2, '0');
                final mm = now.minute.toString().padLeft(2, '0');
                final base = dateAt(fraction);
                final label = base.isNotEmpty ? '$base · $hh:$mm' : '$hh:$mm';
                return Text(
                  label,
                  style: const TextStyle(
                    color: AppColors.priceUp,
                    fontSize: 9.5,
                    fontWeight: FontWeight.w600,
                    fontFeatures: [FontFeature.tabularFigures()],
                  ),
                );
              }
              return Text(
                dateAt(fraction),
                style: const TextStyle(
                  color: AppColors.darkTextMuted,
                  fontSize: 9,
                ),
              );
            }).toList(),
          ),
        ],
      ),
    );
  }

  int? _activeCandleIndex() {
    if (_candles.isEmpty) return null;
    final idx = _hoveredCandleIndex ?? _selectedCandleIndex;
    if (idx == null || idx < 0 || idx >= _candles.length) return null;
    return idx;
  }

  String _formatCompactVol(num vol) {
    if (vol >= 1000000) return '${(vol / 1000000).toStringAsFixed(2)}M';
    if (vol >= 1000) return '${(vol / 1000).toStringAsFixed(1)}K';
    return vol.toInt().toString();
  }

  Widget _buildCandleInspectorBar(AppLocalizations l10n) {
    final idx = _activeCandleIndex();
    if (idx == null) {
      return Text(
        l10n.isVietnamese
            ? 'Chạm hoặc di chuột vào từng cây nến để xem giá lịch sử'
            : 'Tap or hover any candle to inspect historical prices',
        style: const TextStyle(
          color: AppColors.darkTextMuted,
          fontSize: 10.5,
        ),
      );
    }

    final row = _candles[idx];
    final open = (double.tryParse('${row['open_price']}') ?? 0).round();
    final high = (double.tryParse('${row['highest_price']}') ?? 0).round();
    final low = (double.tryParse('${row['lowest_price']}') ?? 0).round();
    final close = (double.tryParse('${row['close_price']}') ?? 0).round();
    final vol = (row['trading_volume'] as num?) ?? 0;
    final isUp = close >= open;
    final cColor = isUp ? AppColors.priceUp : AppColors.priceDown;
    final pct = open > 0 ? ((close - open) / open) * 100 : 0.0;
    final pctSign = pct >= 0 ? '+' : '';
    final dt = DateTime.tryParse('${row['recorded_date'] ?? ''}');
    final dateStr = dt != null
        ? '${dt.day.toString().padLeft(2, '0')}/${dt.month.toString().padLeft(2, '0')}/${dt.year}'
        : '${row['recorded_date'] ?? ''}';

    Widget metric(String label, String val, {Color? color}) => RichText(
          text: TextSpan(
            style: const TextStyle(
              fontSize: 10.5,
              fontFeatures: [FontFeature.tabularFigures()],
            ),
            children: [
              TextSpan(
                text: '$label ',
                style: const TextStyle(color: AppColors.darkTextMuted),
              ),
              TextSpan(
                text: val,
                style: TextStyle(
                  color: color ?? Colors.white,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        );

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
      decoration: BoxDecoration(
        color: AppColors.darkBackground.withValues(alpha: 0.75),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: cColor.withValues(alpha: 0.35),
          width: 0.8,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.calendar_today_rounded, size: 11, color: cColor),
              const SizedBox(width: 5),
              Text(
                dateStr,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 11,
                  fontWeight: FontWeight.w700,
                  fontFeatures: [FontFeature.tabularFigures()],
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                decoration: BoxDecoration(
                  color: cColor.withValues(alpha: 0.16),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  '$pctSign${pct.toStringAsFixed(2)}%',
                  style: TextStyle(
                    color: cColor,
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    fontFeatures: const [FontFeature.tabularFigures()],
                  ),
                ),
              ),
              const Spacer(),
              if (_selectedCandleIndex != null)
                GestureDetector(
                  onTap: () => setState(() => _selectedCandleIndex = null),
                  child: const Icon(
                    Icons.close_rounded,
                    size: 14,
                    color: AppColors.darkTextMuted,
                  ),
                ),
            ],
          ),
          const SizedBox(height: 5),
          Wrap(
            spacing: 10,
            runSpacing: 3,
            children: [
              metric(l10n.isVietnamese ? 'Mở' : 'O', formatBoardPrice(open)),
              metric(
                l10n.isVietnamese ? 'Cao' : 'H',
                formatBoardPrice(high),
                color: AppColors.priceUp,
              ),
              metric(
                l10n.isVietnamese ? 'Thấp' : 'L',
                formatBoardPrice(low),
                color: AppColors.priceDown,
              ),
              metric(
                l10n.isVietnamese ? 'Đóng' : 'C',
                formatBoardPrice(close),
                color: cColor,
              ),
              metric(
                l10n.isVietnamese ? 'KL' : 'Vol',
                _formatCompactVol(vol),
                color: AppColors.darkTextSecondary,
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _priceLine(
    String label,
    String value,
    Color color, {
    bool last = false,
  }) => Padding(
    padding: EdgeInsets.only(bottom: last ? 0 : 14),
    child: Row(
      children: [
        Text(
          label,
          style: const TextStyle(
            color: AppColors.darkTextSecondary,
            fontSize: 12,
          ),
        ),
        const Spacer(),
        Text(
          value,
          style: TextStyle(
            color: color,
            fontSize: 12,
            fontWeight: FontWeight.w700,
            fontFeatures: const [FontFeature.tabularFigures()],
          ),
        ),
      ],
    ),
  );

  Widget _buildMarketDepth(BuildContext context, StockModel stock, AppLocalizations l10n) {
    final ref = stock.referencePrice;
    final ceil = stock.ceilingPrice;
    final flr = stock.floorPrice;

    final liveBids = _orderBook?.bids ?? const <OrderBookLevelModel>[];
    final liveAsks = _orderBook?.asks ?? const <OrderBookLevelModel>[];

    OrderBookLevelModel levelOrEmpty(List<OrderBookLevelModel> list, int idx) =>
        idx < list.length
            ? list[idx]
            : const OrderBookLevelModel(price: 0, volume: 0);

    final b1 = levelOrEmpty(liveBids, 0);
    final b2 = levelOrEmpty(liveBids, 1);
    final b3 = levelOrEmpty(liveBids, 2);

    final a1 = levelOrEmpty(liveAsks, 0);
    final a2 = levelOrEmpty(liveAsks, 1);
    final a3 = levelOrEmpty(liveAsks, 2);

    final allVols = [
      b1.volume,
      b2.volume,
      b3.volume,
      a1.volume,
      a2.volume,
      a3.volume,
    ];
    final maxVol = allVols.fold<int>(1, math.max);

    Color priceColor(int price) {
      if (price <= 0) return AppColors.darkTextMuted;
      if (price == ceil) return AppColors.priceCeiling;
      if (price == flr) return AppColors.priceFloor;
      if (price == ref) return AppColors.priceRef;
      return price > ref ? AppColors.priceUp : AppColors.priceDown;
    }

    return MarketPanel(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      child: Column(
        children: [
          _depthHeader(l10n),
          const SizedBox(height: 8),
          for (final pair in [(b1, a1), (b2, a2), (b3, a3)])
            _depthRow(
              context: context,
              symbol: stock.symbol,
              bidVol: pair.$1.volume,
              bidPrice: pair.$1.price,
              bidColor: priceColor(pair.$1.price),
              bidRatio: pair.$1.volume / maxVol,
              askPrice: pair.$2.price,
              askVol: pair.$2.volume,
              askColor: priceColor(pair.$2.price),
              askRatio: pair.$2.volume / maxVol,
            ),
          const SizedBox(height: 8),
          Text(
            l10n.depthTapHint,
            style: const TextStyle(
              color: AppColors.darkTextMuted,
              fontSize: 10,
            ),
          ),
        ],
      ),
    );
  }

  Widget _depthHeader(AppLocalizations l10n) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
        child: Row(
          children: [
            Expanded(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    l10n.bidQty,
                    style: const TextStyle(
                      color: AppColors.darkTextMuted,
                      fontSize: 9,
                      fontWeight: FontWeight.w700,
                      letterSpacing: .5,
                    ),
                  ),
                  Text(
                    l10n.bidPrice,
                    style: const TextStyle(
                      color: AppColors.darkTextMuted,
                      fontSize: 9,
                      fontWeight: FontWeight.w700,
                      letterSpacing: .5,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    l10n.askPrice,
                    style: const TextStyle(
                      color: AppColors.darkTextMuted,
                      fontSize: 9,
                      fontWeight: FontWeight.w700,
                      letterSpacing: .5,
                    ),
                  ),
                  Text(
                    l10n.askQty,
                    style: const TextStyle(
                      color: AppColors.darkTextMuted,
                      fontSize: 9,
                      fontWeight: FontWeight.w700,
                      letterSpacing: .5,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      );

  Widget _depthRow({
    required BuildContext context,
    required String symbol,
    required int bidVol,
    required int bidPrice,
    required Color bidColor,
    required double bidRatio,
    required int askPrice,
    required int askVol,
    required Color askColor,
    required double askRatio,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        children: [
          // Bên Mua
          Expanded(
            child: InkWell(
              onTap: bidPrice > 0
                  ? () => context.go(
                        '/home/trade?symbol=$symbol&side=BUY&price=${(bidPrice / 1000).toStringAsFixed(2)}',
                      )
                  : null,
              borderRadius: BorderRadius.circular(6),
              child: Stack(
                alignment: Alignment.centerRight,
                children: [
                  if (bidVol > 0)
                    FractionallySizedBox(
                      alignment: Alignment.centerRight,
                      widthFactor: bidRatio.clamp(0.08, 1.0),
                      child: Container(
                        height: 26,
                        decoration: BoxDecoration(
                          color: AppColors.priceUp.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(4),
                        ),
                      ),
                    ),
                  Padding(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          bidVol > 0 ? formatVolume(bidVol) : '—',
                          style: const TextStyle(
                            color: AppColors.darkTextSecondary,
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        Text(
                          bidPrice > 0 ? formatBoardPrice(bidPrice) : '—',
                          style: TextStyle(
                            color: bidColor,
                            fontSize: 12,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          Container(
            width: 1,
            height: 22,
            color: AppColors.darkCardBorder,
            margin: const EdgeInsets.symmetric(horizontal: 6),
          ),
          // Bên Bán
          Expanded(
            child: InkWell(
              onTap: askPrice > 0
                  ? () => context.go(
                        '/home/trade?symbol=$symbol&side=SELL&price=${(askPrice / 1000).toStringAsFixed(2)}',
                      )
                  : null,
              borderRadius: BorderRadius.circular(6),
              child: Stack(
                alignment: Alignment.centerLeft,
                children: [
                  if (askVol > 0)
                    FractionallySizedBox(
                      alignment: Alignment.centerLeft,
                      widthFactor: askRatio.clamp(0.08, 1.0),
                      child: Container(
                        height: 26,
                        decoration: BoxDecoration(
                          color: AppColors.priceDown.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(4),
                        ),
                      ),
                    ),
                  Padding(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          askPrice > 0 ? formatBoardPrice(askPrice) : '—',
                          style: TextStyle(
                            color: askColor,
                            fontSize: 12,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        Text(
                          askVol > 0 ? formatVolume(askVol) : '—',
                          style: const TextStyle(
                            color: AppColors.darkTextSecondary,
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _CandlesPainter extends CustomPainter {
  _CandlesPainter({
    required this.seed,
    required this.positive,
    required this.candles,
    required this.preview,
    this.selectedIndex,
  });
  final int seed;
  final bool positive;
  final List<Map<String, dynamic>> candles;
  final bool preview;
  final int? selectedIndex;
  @override
  void paint(Canvas canvas, Size size) {
    final grid = Paint()
      ..color = AppColors.darkCardBorder
      ..strokeWidth = 1;
    for (var i = 0; i < 4; i++) {
      final y = i * (size.height - 30) / 3;
      canvas.drawLine(Offset(0, y), Offset(size.width, y), grid);
    }
    if (candles.isEmpty && !preview) return;
    if (candles.isNotEmpty) {
      final rows = candles;
      double value(Map<String, dynamic> row, String key) =>
          double.tryParse('${row[key]}') ?? 0;
      final lows = rows.map((r) => value(r, 'lowest_price')).toList();
      final highs = rows.map((r) => value(r, 'highest_price')).toList();
      final min = lows.reduce(math.min);
      final max = highs.reduce(math.max);
      final span = math.max(max - min, 1);
      final gap = size.width / rows.length;
      for (var i = 0; i < rows.length; i++) {
        final row = rows[i];
        final open = value(row, 'open_price');
        final close = value(row, 'close_price');
        final high = value(row, 'highest_price');
        final low = value(row, 'lowest_price');
        final color = close >= open ? AppColors.priceUp : AppColors.priceDown;
        final x = gap * i + gap * .5;
        double y(double v) => 8 + ((max - v) / span) * (size.height - 42);
        canvas.drawLine(
          Offset(x, y(high)),
          Offset(x, y(low)),
          Paint()
            ..color = color.withValues(alpha: .8)
            ..strokeWidth = 1.2,
        );
        final body = Rect.fromLTRB(
          x - gap * .28,
          y(open),
          x + gap * .28,
          y(close),
        );
        canvas.drawRect(
          body.top == body.bottom ? body.inflate(1) : body,
          Paint()..color = color,
        );
        final volume = (row['trading_volume'] as num?)?.toDouble() ?? 0;
        final maxVolume = rows
            .map((r) => (r['trading_volume'] as num?)?.toDouble() ?? 0)
            .fold<double>(1, math.max);
        final volumeHeight = 8 + volume / maxVolume * 18;
        canvas.drawRect(
          Rect.fromLTWH(
            x - gap * .27,
            size.height - volumeHeight,
            gap * .54,
            volumeHeight,
          ),
          Paint()..color = color.withValues(alpha: .25),
        );
      }
      // Subtle live price level line at the latest candle's close price.
      final lastRow = rows.last;
      final lastOpen = value(lastRow, 'open_price');
      final lastClose = value(lastRow, 'close_price');
      final lastColor =
          lastClose >= lastOpen ? AppColors.priceUp : AppColors.priceDown;
      final lastY = 8 + ((max - lastClose) / span) * (size.height - 42);
      final guidePaint = Paint()
        ..color = lastColor.withValues(alpha: 0.45)
        ..strokeWidth = 1.0;
      const dashWidth = 4.0;
      const dashGap = 3.0;
      double startX = 0;
      while (startX < size.width) {
        canvas.drawLine(
          Offset(startX, lastY),
          Offset(math.min(startX + dashWidth, size.width), lastY),
          guidePaint,
        );
        startX += dashWidth + dashGap;
      }
      final lastX = gap * (rows.length - 1) + gap * .5;
      canvas.drawCircle(
        Offset(lastX, lastY),
        3.2,
        Paint()..color = lastColor,
      );
      if (selectedIndex != null &&
          selectedIndex! >= 0 &&
          selectedIndex! < rows.length) {
        final selRow = rows[selectedIndex!];
        final selOpen = value(selRow, 'open_price');
        final selClose = value(selRow, 'close_price');
        final selColor =
            selClose >= selOpen ? AppColors.priceUp : AppColors.priceDown;
        final selX = gap * selectedIndex! + gap * .5;
        final selY = 8 + ((max - selClose) / span) * (size.height - 42);
        canvas.drawRect(
          Rect.fromLTWH(selX - gap * .42, 0, gap * .84, size.height),
          Paint()..color = Colors.white.withValues(alpha: 0.06),
        );
        canvas.drawLine(
          Offset(selX, 0),
          Offset(selX, size.height),
          Paint()
            ..color = Colors.white.withValues(alpha: 0.35)
            ..strokeWidth = 1.0,
        );
        canvas.drawCircle(
          Offset(selX, selY),
          4.5,
          Paint()..color = Colors.white,
        );
        canvas.drawCircle(
          Offset(selX, selY),
          3.0,
          Paint()..color = selColor,
        );
      }
      return;
    }
    var value = 0.47;
    final random = math.Random(seed);
    const count = 34;
    final gap = size.width / count;
    for (var i = 0; i < count; i++) {
      final drift = positive ? .006 : -.004;
      final open = value;
      value = (value + (random.nextDouble() - .48) * .11 + drift).clamp(
        .16,
        .86,
      );
      final close = value;
      final high = math.max(open, close) + random.nextDouble() * .07;
      final low = math.min(open, close) - random.nextDouble() * .06;
      final color = close >= open ? AppColors.priceUp : AppColors.priceDown;
      final x = gap * i + gap * .5;
      double y(double v) => 8 + (1 - v) * (size.height - 42);
      final wick = Paint()
        ..color = color.withValues(alpha: .8)
        ..strokeWidth = 1.2;
      canvas.drawLine(Offset(x, y(high)), Offset(x, y(low)), wick);
      final body = Rect.fromLTRB(
        x - gap * .28,
        y(open),
        x + gap * .28,
        y(close),
      );
      canvas.drawRect(
        body.top == body.bottom ? body.inflate(1) : body,
        Paint()..color = color,
      );
      final volHeight = 8 + random.nextDouble() * 18;
      canvas.drawRect(
        Rect.fromLTWH(
          x - gap * .27,
          size.height - volHeight,
          gap * .54,
          volHeight,
        ),
        Paint()..color = color.withValues(alpha: .25),
      );
    }
  }

  @override
  bool shouldRepaint(covariant _CandlesPainter old) =>
      old.seed != seed ||
      old.positive != positive ||
      old.preview != preview ||
      old.selectedIndex != selectedIndex ||
      !identical(old.candles, candles);
}
