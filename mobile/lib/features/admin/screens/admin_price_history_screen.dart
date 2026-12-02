import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/theme/app_colors.dart';
import '../../../providers/app_providers.dart';
import '../data/models/admin_candle_model.dart';
import '../data/models/admin_page.dart';
import '../data/models/admin_stock_model.dart';
import '../providers/admin_providers.dart';
import '../widgets/admin_candle_chart.dart';
import '../widgets/admin_widgets.dart';
import 'admin_candle_form_screen.dart';

class AdminPriceHistoryScreen extends ConsumerStatefulWidget {
  const AdminPriceHistoryScreen({super.key});

  @override
  ConsumerState<AdminPriceHistoryScreen> createState() =>
      _AdminPriceHistoryScreenState();
}

class _AdminPriceHistoryScreenState
    extends ConsumerState<AdminPriceHistoryScreen> {
  AdminStockModel? _stock;
  int _page = 1;
  bool _syncing = false;
  Timer? _liveTimer;

  @override
  void dispose() {
    _liveTimer?.cancel();
    super.dispose();
  }

  void _startAutoSyncTimer() {
    _liveTimer?.cancel();
    _liveTimer = Timer.periodic(
      const Duration(seconds: 15),
      (_) => _syncLiveHistory(silent: true),
    );
  }

  Future<void> _pickStock() async {
    final isVi = ref.read(l10nProvider).isVietnamese;
    final repo = ref.read(adminRepositoryProvider);
    final picked = await showAdminSearchPicker<AdminStockModel>(
      context,
      title: isVi ? 'Chọn mã cổ phiếu' : 'Select Stock Symbol',
      searchHint: isVi
          ? 'Tìm mã cổ phiếu hoặc tên công ty...'
          : 'Search symbol or company name...',
      loadItems: (q) async =>
          (await repo.listStocks(q: q.isEmpty ? null : q, pageSize: 50)).items,
      itemTitle: (s) => '${s.stockSymbol} · ${s.exchange}',
      itemSubtitle: (s) => s.companyName,
    );
    if (picked != null && mounted) {
      setState(() {
        _stock = picked;
        _page = 1;
      });
      _syncLiveHistory(silent: true);
      _startAutoSyncTimer();
    }
  }

  Future<void> _syncLiveHistory({bool silent = false}) async {
    if (_syncing) return;
    final isVi = ref.read(l10nProvider).isVietnamese;
    final stock = _stock;
    if (silent && stock == null) return;
    if (!silent && stock == null) {
      final confirm = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          backgroundColor: AppColors.darkSurface,
          title: Text(
            isVi
                ? 'Đồng bộ giá thực toàn thị trường'
                : 'Sync Real Prices for Entire Market',
            style: const TextStyle(color: Colors.white),
          ),
          content: Text(
            isVi
                ? 'Kéo dữ liệu nến ngày từ DNSE và giá trong phiên từ SSI cho toàn bộ mã cổ phiếu đang hoạt động?'
                : 'Fetch daily candle data from DNSE and intraday prices from SSI for all active stocks?',
            style: const TextStyle(color: AppColors.darkTextSecondary),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: Text(isVi ? 'Hủy' : 'Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(ctx).pop(true),
              child: Text(isVi ? 'Đồng bộ' : 'Sync'),
            ),
          ],
        ),
      );
      if (confirm != true || !mounted) return;
    }

    setState(() => _syncing = true);
    try {
      final result = await ref
          .read(adminRepositoryProvider)
          .syncPriceHistory(stockSymbol: stock?.stockSymbol);
      if (!mounted) return;
      if (!silent) {
        setState(() => _page = 1);
      }
      ref.invalidate(adminCandlesProvider);
      ref.invalidate(adminStocksProvider);

      if (!silent) {
        final targetLabel = stock != null
            ? stock.stockSymbol
            : (isVi
                ? '${result.syncedStocks}/${result.totalStocks} mã'
                : '${result.syncedStocks}/${result.totalStocks} symbols');
        final latestPart = result.displayLatestDate != null
            ? (isVi
                ? ' · mới nhất ${result.displayLatestDate}'
                : ' · latest ${result.displayLatestDate}')
            : '';
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              isVi
                  ? 'Đã đồng bộ $targetLabel: +${result.insertedCandles} mới, '
                      '${result.updatedCandles} cập nhật$latestPart'
                  : 'Synced $targetLabel: +${result.insertedCandles} new, '
                      '${result.updatedCandles} updated$latestPart',
            ),
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      if (!silent) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: AppColors.priceDown,
            content: Text(
              isVi
                  ? 'Đồng bộ giá thực thất bại: $e'
                  : 'Real price sync failed: $e',
            ),
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _syncing = false);
    }
  }

  Future<void> _openForm({AdminCandleModel? candle}) async {
    final stock = _stock;
    if (stock == null) return;
    final changed = await Navigator.of(context).push<bool>(
      MaterialPageRoute<bool>(
        builder: (_) => AdminCandleFormScreen(stock: stock, candle: candle),
      ),
    );
    if (changed == true) ref.invalidate(adminCandlesProvider);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = ref.watch(l10nProvider);
    final isVi = l10n.isVietnamese;
    final stock = _stock;
    final async = stock == null
        ? null
        : ref.watch(
            adminCandlesProvider(
              AdminCandleQuery(stockSymbol: stock.stockSymbol, page: _page),
            ),
          );

    return Scaffold(
      backgroundColor: AppColors.darkBackground,
      appBar: AppBar(
        backgroundColor: AppColors.darkBackground,
        foregroundColor: Colors.white,
        elevation: 0,
        title: Text(isVi ? 'Lịch sử giá' : 'Price History'),
        actions: [
          if (_syncing)
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 14),
              child: Center(
                child: SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                ),
              ),
            )
          else
            IconButton(
              tooltip: stock == null
                  ? (isVi
                      ? 'Đồng bộ giá thực tất cả mã'
                      : 'Sync real prices for all')
                  : (isVi
                      ? 'Đồng bộ giá thực ${stock.stockSymbol}'
                      : 'Sync real prices for ${stock.stockSymbol}'),
              icon: const Icon(Icons.sync_rounded),
              onPressed: () => _syncLiveHistory(silent: false),
            ),
          IconButton(
            tooltip: isVi ? 'Thêm phiên giá' : 'Add Price Session',
            icon: const Icon(Icons.post_add_rounded),
            onPressed: stock == null ? null : () => _openForm(),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
        children: [
          AdminCard(
            onTap: _pickStock,
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    stock == null
                        ? (isVi
                            ? 'Chọn mã cổ phiếu...'
                            : 'Select stock symbol...')
                        : '${stock.stockSymbol} · ${stock.companyName}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      color: stock == null
                          ? AppColors.darkTextMuted
                          : Colors.white,
                    ),
                  ),
                ),
                const Icon(
                  Icons.arrow_drop_down_rounded,
                  color: AppColors.darkTextMuted,
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          if (async == null)
            _hint(
              Icons.show_chart_rounded,
              isVi
                  ? 'Chọn mã cổ phiếu để xem lịch sử giá'
                  : 'Select a stock symbol to view price history',
            )
          else
            async.when(
              loading: () => const Padding(
                padding: EdgeInsets.all(48),
                child: Center(child: CircularProgressIndicator()),
              ),
              error: (e, _) => AdminCard(
                onTap: () => ref.invalidate(adminCandlesProvider),
                child: Text(
                  isVi
                      ? 'Không tải được lịch sử giá: $e\nBấm để thử lại.'
                      : 'Failed to load price history: $e\nTap to retry.',
                  style: const TextStyle(color: AppColors.priceDown),
                ),
              ),
              data: (page) {
                if (page.items.isEmpty) {
                  return _hint(
                    Icons.candlestick_chart_outlined,
                    isVi
                        ? 'Mã này chưa có dữ liệu nến'
                        : 'No candle data for this symbol',
                  );
                }
                // Danh sách xếp ngày giảm dần; biểu đồ cần cũ đến mới.
                final ascending = page.items.reversed.toList();
                return Column(
                  children: [
                    AdminCard(
                      padding: const EdgeInsets.fromLTRB(8, 12, 8, 8),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Padding(
                            padding: const EdgeInsets.only(left: 8, bottom: 8),
                            child: Text(
                              '${isVi ? 'Biểu đồ nến' : 'Candle chart'} · '
                              '${ascending.length} ${isVi ? 'phiên' : 'sessions'} '
                              '(${isVi ? 'trang' : 'page'} $_page)',
                              style: const TextStyle(
                                color: AppColors.darkTextSecondary,
                                fontSize: 12,
                              ),
                            ),
                          ),
                          AdminCandleChart(candles: ascending),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    for (final c in page.items) ...[
                      _candleTile(c, isVi),
                      const SizedBox(height: 8),
                    ],
                    _pager(page, isVi),
                  ],
                );
              },
            ),
        ],
      ),
    );
  }

  Widget _hint(IconData icon, String text) {
    return Padding(
      padding: const EdgeInsets.only(top: 48),
      child: Column(
        children: [
          Icon(icon, size: 48, color: AppColors.darkTextMuted),
          const SizedBox(height: 12),
          Text(
            text,
            style: const TextStyle(color: AppColors.darkTextSecondary),
          ),
        ],
      ),
    );
  }

  Widget _candleTile(AdminCandleModel c, bool isVi) {
    final color = c.isUp ? AppColors.priceUp : AppColors.priceDown;
    return AdminCard(
      onTap: () => _openForm(candle: c),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  c.displayDate,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  '${isVi ? 'Mở' : 'Open'} ${formatNumber(c.openPrice)} · '
                  '${isVi ? 'Cao' : 'High'} ${formatNumber(c.highestPrice)} · '
                  '${isVi ? 'Thấp' : 'Low'} ${formatNumber(c.lowestPrice)}',
                  style: const TextStyle(
                    color: AppColors.darkTextMuted,
                    fontSize: 11,
                  ),
                ),
                Text(
                  '${isVi ? 'KL' : 'Vol'} ${formatNumber(c.tradingVolume.toString())}',
                  style: const TextStyle(
                    color: AppColors.darkTextMuted,
                    fontSize: 11,
                  ),
                ),
              ],
            ),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                isVi ? 'Đóng' : 'Close',
                style: const TextStyle(
                  color: AppColors.darkTextMuted,
                  fontSize: 10,
                ),
              ),
              Text(
                formatNumber(c.closePrice),
                style: TextStyle(
                  color: color,
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _pager(AdminPage<AdminCandleModel> page, bool isVi) {
    return AdminPaginationBar(
      page: page.page,
      totalPages: page.totalPages,
      total: page.total,
      itemName: isVi ? 'phiên' : 'sessions',
      padding: EdgeInsets.zero,
      onPrevious: page.page > 1 ? () => setState(() => _page = page.page - 1) : null,
      onNext: page.page < page.totalPages
          ? () => setState(() => _page = page.page + 1)
          : null,
    );
  }
}