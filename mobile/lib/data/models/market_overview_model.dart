import 'stock_model.dart';

double _toDouble(dynamic value) {
  if (value is num) return value.toDouble();
  return double.tryParse('${value ?? 0}') ?? 0.0;
}

int _toInt(dynamic value) {
  if (value is int) return value;
  if (value is num) return value.toInt();
  return int.tryParse('${value ?? 0}') ?? 0;
}

class MarketIndexModel {
  final String indexId;
  final String exchange;
  final double indexValue;
  final double prevIndexValue;
  final double change;
  final double changePercent;
  final int totalVolume;
  final double totalValue;
  final int buyForeignQty;
  final int sellForeignQty;
  final int ceiling;
  final int advances;
  final int nochanges;
  final int declines;
  final int floor;

  const MarketIndexModel({
    required this.indexId,
    required this.exchange,
    required this.indexValue,
    required this.prevIndexValue,
    required this.change,
    required this.changePercent,
    required this.totalVolume,
    required this.totalValue,
    required this.buyForeignQty,
    required this.sellForeignQty,
    required this.ceiling,
    required this.advances,
    required this.nochanges,
    required this.declines,
    required this.floor,
  });

  bool get isPositive => change >= 0;

  factory MarketIndexModel.fromJson(Map<String, dynamic> json) {
    return MarketIndexModel(
      indexId: '${json['index_id'] ?? ''}',
      exchange: '${json['exchange'] ?? ''}',
      indexValue: _toDouble(json['index_value']),
      prevIndexValue: _toDouble(json['prev_index_value']),
      change: _toDouble(json['change']),
      changePercent: _toDouble(json['change_percent']),
      totalVolume: _toInt(json['total_volume']),
      totalValue: _toDouble(json['total_value']),
      buyForeignQty: _toInt(json['buy_foreign_qty']),
      sellForeignQty: _toInt(json['sell_foreign_qty']),
      ceiling: _toInt(json['ceiling']),
      advances: _toInt(json['advances']),
      nochanges: _toInt(json['nochanges']),
      declines: _toInt(json['declines']),
      floor: _toInt(json['floor']),
    );
  }
}

class MarketBreadthModel {
  final int ceiling;
  final int advances;
  final int nochanges;
  final int declines;
  final int floor;

  const MarketBreadthModel({
    required this.ceiling,
    required this.advances,
    required this.nochanges,
    required this.declines,
    required this.floor,
  });

  int get total => ceiling + advances + nochanges + declines + floor;

  factory MarketBreadthModel.fromJson(Map<String, dynamic> json) {
    return MarketBreadthModel(
      ceiling: _toInt(json['ceiling']),
      advances: _toInt(json['advances']),
      nochanges: _toInt(json['nochanges']),
      declines: _toInt(json['declines']),
      floor: _toInt(json['floor']),
    );
  }

  factory MarketBreadthModel.fromStocks(List<StockModel> stocks) {
    int c = 0, a = 0, n = 0, d = 0, f = 0;
    for (final s in stocks) {
      if (s.ceilingPrice > 0 && s.currentPrice >= s.ceilingPrice) {
        c++;
      } else if (s.floorPrice > 0 && s.currentPrice <= s.floorPrice) {
        f++;
      } else if (s.currentPrice > s.referencePrice) {
        a++;
      } else if (s.currentPrice < s.referencePrice) {
        d++;
      } else {
        n++;
      }
    }
    return MarketBreadthModel(
      ceiling: c,
      advances: a,
      nochanges: n,
      declines: d,
      floor: f,
    );
  }
}

class MarketOverviewModel {
  final List<MarketIndexModel> indices;
  final MarketBreadthModel breadth;
  final String dataSource;

  const MarketOverviewModel({
    required this.indices,
    required this.breadth,
    required this.dataSource,
  });

  factory MarketOverviewModel.fromJson(Map<String, dynamic> json) {
    final rawIndices = json['indices'] as List? ?? const [];
    final rawBreadth = json['breadth'] as Map<String, dynamic>? ?? const {};
    return MarketOverviewModel(
      indices: rawIndices
          .map((e) => MarketIndexModel.fromJson(Map<String, dynamic>.from(e as Map)))
          .toList(),
      breadth: MarketBreadthModel.fromJson(rawBreadth),
      dataSource: '${json['data_source'] ?? 'LIVE'}',
    );
  }
}

class OrderBookLevelModel {
  final int price;
  final int volume;

  const OrderBookLevelModel({
    required this.price,
    required this.volume,
  });

  factory OrderBookLevelModel.fromJson(Map<String, dynamic> json) {
    return OrderBookLevelModel(
      price: _toDouble(json['price']).round(),
      volume: _toInt(json['volume']),
    );
  }
}

class StockOrderBookModel {
  final String stockSymbol;
  final List<OrderBookLevelModel> bids;
  final List<OrderBookLevelModel> asks;
  final String dataSource;

  const StockOrderBookModel({
    required this.stockSymbol,
    required this.bids,
    required this.asks,
    required this.dataSource,
  });

  bool get hasLiveDepth => bids.isNotEmpty || asks.isNotEmpty;

  factory StockOrderBookModel.fromJson(Map<String, dynamic> json) {
    final rawBids = json['bids'] as List? ?? const [];
    final rawAsks = json['asks'] as List? ?? const [];
    return StockOrderBookModel(
      stockSymbol: '${json['stock_symbol'] ?? ''}',
      bids: rawBids
          .map((e) => OrderBookLevelModel.fromJson(Map<String, dynamic>.from(e as Map)))
          .toList(),
      asks: rawAsks
          .map((e) => OrderBookLevelModel.fromJson(Map<String, dynamic>.from(e as Map)))
          .toList(),
      dataSource: '${json['data_source'] ?? 'LIVE'}',
    );
  }
}
