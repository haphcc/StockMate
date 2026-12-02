import 'dart:async';
import 'package:flutter/material.dart';
import '../theme/app_colors.dart';

/// Compact live clock badge showing exact current time (HH:mm:ss · dd/MM/yyyy)
/// so users can immediately tell that quotes and charts reflect the current moment.
class LiveClockBadge extends StatefulWidget {
  final bool showDate;
  final bool showPillBackground;
  final double fontSize;

  const LiveClockBadge({
    super.key,
    this.showDate = true,
    this.showPillBackground = true,
    this.fontSize = 11,
  });

  @override
  State<LiveClockBadge> createState() => _LiveClockBadgeState();
}

class _LiveClockBadgeState extends State<LiveClockBadge> {
  late DateTime _now;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _now = DateTime.now();
    _timer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) {
        setState(() => _now = DateTime.now());
      }
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  String _format(DateTime dt) {
    final hh = dt.hour.toString().padLeft(2, '0');
    final mm = dt.minute.toString().padLeft(2, '0');
    final ss = dt.second.toString().padLeft(2, '0');
    if (!widget.showDate) return '$hh:$mm:$ss';
    final dd = dt.day.toString().padLeft(2, '0');
    final mo = dt.month.toString().padLeft(2, '0');
    final yyyy = dt.year.toString();
    return '$hh:$mm:$ss · $dd/$mo/$yyyy';
  }

  @override
  Widget build(BuildContext context) {
    final content = Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 6,
          height: 6,
          decoration: const BoxDecoration(
            color: AppColors.priceUp,
            shape: BoxShape.circle,
          ),
        ),
        const SizedBox(width: 6),
        Icon(
          Icons.schedule_rounded,
          size: widget.fontSize + 1.5,
          color: AppColors.darkTextSecondary,
        ),
        const SizedBox(width: 4),
        Text(
          _format(_now),
          style: TextStyle(
            color: AppColors.darkTextSecondary,
            fontSize: widget.fontSize,
            fontWeight: FontWeight.w600,
            fontFeatures: const [FontFeature.tabularFigures()],
          ),
        ),
      ],
    );

    if (!widget.showPillBackground) return content;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: AppColors.darkCard,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: AppColors.darkCardBorder,
          width: 0.8,
        ),
      ),
      child: content,
    );
  }
}
