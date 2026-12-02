import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/theme/price_colors.dart';
import '../../../data/models/market_overview_model.dart';
import '../../../data/models/stock_model.dart';
import '../../../l10n/app_localizations.dart';

abstract final class DashboardDialogs {
  /// Opens a stock action sheet allowing the user to view quick details and trade immediately.
  static void showStockActionSheet(BuildContext context, StockModel stock) {
    final l10n = AppLocalizations.of(context);
    Color priceColor;
    switch (stock.priceState) {
      case PriceState.ceiling:
        priceColor = AppColors.priceCeiling;
      case PriceState.floor:
        priceColor = AppColors.priceFloor;
      case PriceState.up:
        priceColor = AppColors.priceUp;
      case PriceState.down:
        priceColor = AppColors.priceDown;
      case PriceState.reference:
        priceColor = AppColors.priceRef;
    }

    final priceFormatted = (stock.currentPrice / 1000).toStringAsFixed(1);
    final refFormatted = (stock.referencePrice / 1000).toStringAsFixed(1);
    final ceilFormatted = (stock.ceilingPrice / 1000).toStringAsFixed(1);
    final floorFormatted = (stock.floorPrice / 1000).toStringAsFixed(1);
    final volumeFormatted = stock.totalVolume >= 1000000
        ? '${(stock.totalVolume / 1000000).toStringAsFixed(1)}M'
        : stock.totalVolume >= 1000
            ? '${(stock.totalVolume / 1000).toStringAsFixed(1)}K'
            : stock.totalVolume.toString();

    showModalBottomSheet<void>(
      context: context,
      useRootNavigator: true,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (sheetCtx) => SafeArea(
        top: false,
        child: Container(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
          decoration: const BoxDecoration(
            color: AppColors.darkCard,
            borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
            border: Border(top: BorderSide(color: AppColors.darkCardBorder)),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  margin: const EdgeInsets.only(bottom: 14),
                  width: 36,
                  height: 4,
                  decoration: BoxDecoration(
                    color: AppColors.darkCardBorder,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Text(
                        stock.symbol,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppColors.darkBackground,
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(color: AppColors.darkCardBorder),
                        ),
                        child: Text(
                          stock.exchange,
                          style: const TextStyle(
                            color: AppColors.darkTextSecondary,
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        '$priceFormatted đ',
                        style: TextStyle(
                          color: priceColor,
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      Text(
                        '${stock.changeAmount >= 0 ? '+' : ''}${stock.changePercent.toStringAsFixed(2)}%',
                        style: TextStyle(
                          color: priceColor,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Text(
                stock.companyName,
                style: const TextStyle(color: AppColors.darkTextSecondary, fontSize: 13),
              ),
              const SizedBox(height: 16),

              // Price Details Grid
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppColors.darkBackground,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: AppColors.darkCardBorder),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceAround,
                  children: [
                    _statItem(l10n.statRef, refFormatted, AppColors.priceRef),
                    _statItem(l10n.statCeil, ceilFormatted, AppColors.priceCeiling),
                    _statItem(l10n.statFloor, floorFormatted, AppColors.priceFloor),
                    _statItem(l10n.statVolume, volumeFormatted, Colors.white),
                  ],
                ),
              ),
              const SizedBox(height: 20),

              // Trade Actions
              Row(
                children: [
                  Expanded(
                    child: ElevatedButton.icon(
                      onPressed: () {
                        Navigator.of(sheetCtx).pop();
                        context.go('/home/trade?symbol=${stock.symbol}&side=buy&price=$priceFormatted');
                      },
                      icon: const Icon(Icons.arrow_upward_rounded, size: 18),
                      label: Text('${l10n.buyAction} ${stock.symbol}'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppColors.primary,
                        foregroundColor: Colors.black,
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        textStyle: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: ElevatedButton.icon(
                      onPressed: () {
                        Navigator.of(sheetCtx).pop();
                        context.go('/home/trade?symbol=${stock.symbol}&side=sell&price=$priceFormatted');
                      },
                      icon: const Icon(Icons.arrow_downward_rounded, size: 18),
                      label: Text('${l10n.sellAction} ${stock.symbol}'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppColors.priceDown,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        textStyle: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              SizedBox(
                width: double.infinity,
                child: OutlinedButton.icon(
                  onPressed: () {
                    Navigator.of(sheetCtx).pop();
                    context.push('/home/overview/stock/${stock.symbol}');
                  },
                  icon: const Icon(Icons.candlestick_chart_rounded, size: 18),
                  label: Text(l10n.isVietnamese ? 'Xem biểu đồ nến & chi tiết' : 'Candlestick Chart & Details'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.white,
                    side: const BorderSide(color: AppColors.darkCardBorder),
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  static Widget _statItem(String label, String value, Color color) {
    return Column(
      children: [
        Text(label, style: const TextStyle(color: AppColors.darkTextSecondary, fontSize: 11)),
        const SizedBox(height: 4),
        Text(
          value,
          style: TextStyle(color: color, fontSize: 13, fontWeight: FontWeight.bold),
        ),
      ],
    );
  }

  /// Opens the details dialog for an Index (VN-INDEX, VN30, HNX-INDEX).
  static void showIndexDetailDialog(
    BuildContext context, {
    required String title,
    required String points,
    required String change,
    required bool isPositive,
    MarketIndexModel? index,
  }) {
    final l10n = AppLocalizations.of(context);
    final color = isPositive ? AppColors.primary : AppColors.priceDown;
    final numFmt = NumberFormat('#,##0.0', 'en_US');

    final turnoverBillion = index != null ? index.totalValue / 1e9 : 0.0;
    final volumeMillion = index != null ? index.totalVolume / 1e6 : 0.0;
    final foreignNetMillion =
        index != null ? (index.buyForeignQty - index.sellForeignQty) / 1e6 : 0.0;
    final foreignSign = foreignNetMillion >= 0 ? '+' : '';
    final breadthStr = index != null
        ? '${index.advances} / ${index.declines} / ${index.nochanges}'
        : '-- / -- / --';

    showDialog<void>(
      context: context,
      builder: (dialogCtx) => AlertDialog(
        backgroundColor: AppColors.darkCard,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: AppColors.darkCardBorder),
        ),
        title: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(title, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: color.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(6),
              ),
              child: Text(
                change,
                style: TextStyle(color: color, fontWeight: FontWeight.bold, fontSize: 12),
              ),
            ),
          ],
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              points,
              style: TextStyle(
                color: color,
                fontSize: 26,
                fontWeight: FontWeight.bold,
                letterSpacing: -0.5,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              l10n.isVietnamese
                  ? 'Dữ liệu chỉ số trực tiếp từ SSI iBoard'
                  : 'Live index data from SSI iBoard',
              style: const TextStyle(color: AppColors.darkTextSecondary, fontSize: 12),
            ),
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppColors.darkBackground,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppColors.darkCardBorder),
              ),
              child: Column(
                children: [
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Tổng giá trị giao dịch' : 'Total Turnover',
                    value: index != null
                        ? (l10n.isVietnamese
                            ? '${numFmt.format(turnoverBillion)} tỷ VNĐ'
                            : '${numFmt.format(turnoverBillion)}B VND')
                        : '--',
                  ),
                  const SizedBox(height: 8),
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Tổng khối lượng' : 'Total Volume',
                    value: index != null
                        ? (l10n.isVietnamese
                            ? '${numFmt.format(volumeMillion)} triệu CP'
                            : '${numFmt.format(volumeMillion)}M shares')
                        : '--',
                  ),
                  const SizedBox(height: 8),
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Khối ngoại mua/bán ròng' : 'Foreign Net Volume',
                    value: index != null
                        ? (l10n.isVietnamese
                            ? '$foreignSign${numFmt.format(foreignNetMillion)} triệu CP'
                            : '$foreignSign${numFmt.format(foreignNetMillion)}M shares')
                        : '--',
                    valueColor: foreignNetMillion >= 0 ? AppColors.priceUp : AppColors.priceDown,
                  ),
                  const SizedBox(height: 8),
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Số mã Tăng / Giảm / Đứng' : 'Gainers / Losers / Flat',
                    value: breadthStr,
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogCtx).pop(),
            child: Text(l10n.isVietnamese ? 'Đóng' : 'Close', style: const TextStyle(color: AppColors.primary)),
          ),
        ],
      ),
    );
  }

  /// Opens the Market Breadth detailed overview dialog.
  static void showMarketBreadthDialog(
    BuildContext context, {
    MarketBreadthModel? breadth,
  }) {
    final l10n = AppLocalizations.of(context);
    final b = breadth ??
        const MarketBreadthModel(
          ceiling: 0,
          advances: 0,
          nochanges: 0,
          declines: 0,
          floor: 0,
        );
    final total = b.total;
    String fmtCount(int count) {
      final pct = total > 0 ? (count * 100 / total).toStringAsFixed(1) : '0.0';
      return l10n.isVietnamese ? '$count mã ($pct%)' : '$count symbols ($pct%)';
    }

    final bullCount = b.ceiling + b.advances;
    final bearCount = b.declines + b.floor;
    final bullPct = total > 0 ? (bullCount * 100 / total).toStringAsFixed(1) : '0.0';
    final bearPct = total > 0 ? (bearCount * 100 / total).toStringAsFixed(1) : '0.0';
    final bool buyersLead = bullCount >= bearCount;
    final insight = total == 0
        ? (l10n.isVietnamese
            ? 'Đang tải dữ liệu độ rộng thị trường...'
            : 'Loading live market breadth...')
        : buyersLead
            ? (l10n.isVietnamese
                ? 'Nhận định: Phe mua đang chiếm ưu thế với $bullPct% mã tăng/trần trên hai sàn HOSE & HNX.'
                : 'Insight: Buyers lead with $bullPct% advancing/ceiling stocks across HOSE & HNX.')
            : (l10n.isVietnamese
                ? 'Nhận định: Áp lực bán đang chiếm ưu thế với $bearPct% mã giảm/sàn trên hai sàn HOSE & HNX.'
                : 'Insight: Sellers lead with $bearPct% declining/floor stocks across HOSE & HNX.');

    showDialog<void>(
      context: context,
      builder: (dialogCtx) => AlertDialog(
        backgroundColor: AppColors.darkCard,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: AppColors.darkCardBorder),
        ),
        title: Row(
          children: [
            const Icon(Icons.bar_chart_rounded, color: AppColors.primary),
            const SizedBox(width: 8),
            Text(
              l10n.isVietnamese ? 'Độ rộng toàn thị trường' : 'Market Breadth Overview',
              style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.bold),
            ),
          ],
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              l10n.isVietnamese
                  ? 'Phân bổ trạng thái thực tế các mã cổ phiếu đang giao dịch trên HOSE & HNX:'
                  : 'Live status distribution of active stocks traded across HOSE & HNX:',
              style: const TextStyle(color: AppColors.darkTextSecondary, fontSize: 12, height: 1.4),
            ),
            const SizedBox(height: 14),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppColors.darkBackground,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppColors.darkCardBorder),
              ),
              child: Column(
                children: [
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Mã kịch trần' : 'Ceiling',
                    value: fmtCount(b.ceiling),
                    valueColor: AppColors.priceCeiling,
                  ),
                  const SizedBox(height: 8),
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Mã tăng giá' : 'Gainers',
                    value: fmtCount(b.advances),
                    valueColor: AppColors.primary,
                  ),
                  const SizedBox(height: 8),
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Mã tham chiếu' : 'Reference',
                    value: fmtCount(b.nochanges),
                    valueColor: const Color(0xFF06B6D4),
                  ),
                  const SizedBox(height: 8),
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Mã giảm giá' : 'Losers',
                    value: fmtCount(b.declines),
                    valueColor: const Color(0xFFF87171),
                  ),
                  const SizedBox(height: 8),
                  _DetailRow(
                    label: l10n.isVietnamese ? 'Mã chạm sàn' : 'Floor',
                    value: fmtCount(b.floor),
                    valueColor: const Color(0xFF38BDF8),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
            Text(
              insight,
              style: TextStyle(
                color: buyersLead ? AppColors.primary : AppColors.priceDown,
                fontSize: 12,
                height: 1.4,
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogCtx).pop(),
            child: Text(l10n.isVietnamese ? 'Đóng' : 'Close', style: const TextStyle(color: AppColors.primary)),
          ),
        ],
      ),
    );
  }

  /// Opens the Hot News detailed article dialog.
  static void showHotNewsDialog(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    showDialog<void>(
      context: context,
      builder: (dialogCtx) => AlertDialog(
        backgroundColor: AppColors.darkCard,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: AppColors.darkCardBorder),
        ),
        title: Row(
          children: [
            const Icon(Icons.stars_rounded, color: Color(0xFFC084FC)),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                l10n.isVietnamese ? 'Điểm nóng thị trường' : 'Market Highlights',
                style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.bold),
              ),
            ),
          ],
        ),
        content: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                l10n.hotNewsHeadline,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  height: 1.3,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                l10n.isVietnamese
                    ? 'Ngày hôm nay, chỉ số VN-Index ghi nhận đà bứt phá mạnh mẽ vượt ngưỡng kháng cự tâm lý. Nhóm cổ phiếu công nghệ thông tin (FPT, ELC) và bán lẻ (MWG, FRT, DGW) dẫn dắt chỉ số tăng điểm với thanh khoản đột biến.'
                    : 'Today, the VN-Index achieved a strong breakthrough past psychological resistance. Tech (FPT, ELC) and Retail (MWG, FRT, DGW) led gains with surging liquidity.',
                style: const TextStyle(color: AppColors.darkTextSecondary, fontSize: 13, height: 1.45),
              ),
              const SizedBox(height: 12),
              Text(
                l10n.isVietnamese ? 'Điểm nổi bật phiên giao dịch:' : 'Trading Session Highlights:',
                style: const TextStyle(color: AppColors.primary, fontSize: 13, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 6),
              Text(
                l10n.isVietnamese
                    ? '• Khối ngoại mua ròng hơn 420 tỷ đồng, tập trung mạnh nhất vào SSI (+150 tỷ), MWG (+95 tỷ) và FPT (+80 tỷ).\n• Nhóm ngành Thép (HPG, HSG) giữ vững vùng tham chiếu, sẵn sàng cho nhịp tích lũy mới.\n• Khuyến nghị: Nhà đầu tư duy trì tỷ trọng danh mục ở mức an toàn 60-70% cổ phiếu.'
                    : '• Foreign net buy exceeded 420B VND, led by SSI (+150B), MWG (+95B) and FPT (+80B).\n• Steel sector (HPG, HSG) held firm at reference, priming for accumulation.\n• Strategy: Maintain equity allocation at a safe 60-70%.',
                style: const TextStyle(color: AppColors.darkTextSecondary, fontSize: 12, height: 1.45),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogCtx).pop(),
            child: Text(l10n.isVietnamese ? 'Đóng' : 'Close', style: const TextStyle(color: AppColors.primary)),
          ),
        ],
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;
  final Color valueColor;

  const _DetailRow({
    required this.label,
    required this.value,
    this.valueColor = Colors.white,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Expanded(
          child: Text(
            label,
            style: const TextStyle(color: AppColors.darkTextSecondary, fontSize: 12),
          ),
        ),
        const SizedBox(width: 8),
        Text(
          value,
          style: TextStyle(color: valueColor, fontSize: 12, fontWeight: FontWeight.bold),
        ),
      ],
    );
  }
}
