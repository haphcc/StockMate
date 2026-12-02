import 'dart:async';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/network/api_endpoints.dart';
import '../../../data/models/stock_model.dart';
import '../../../data/models/account_model.dart';
import '../../../data/models/market_overview_model.dart';
import '../../../data/models/portfolio_model.dart';
import '../../../providers/app_providers.dart';
import '../../../providers/selected_account_provider.dart';
import '../../auth/providers/auth_provider.dart';

const Duration kMarketRefreshInterval = Duration(seconds: 2);

class LiveMarketState {
  final List<StockModel> stocks;
  final MarketOverviewModel? overview;
  final DateTime? lastUpdatedAt;
  final int? lastLoadDurationMs;
  final bool isRefreshing;

  const LiveMarketState({
    this.stocks = const [],
    this.overview,
    this.lastUpdatedAt,
    this.lastLoadDurationMs,
    this.isRefreshing = false,
  });

  LiveMarketState copyWith({
    List<StockModel>? stocks,
    MarketOverviewModel? overview,
    DateTime? lastUpdatedAt,
    int? lastLoadDurationMs,
    bool? isRefreshing,
  }) {
    return LiveMarketState(
      stocks: stocks ?? this.stocks,
      overview: overview ?? this.overview,
      lastUpdatedAt: lastUpdatedAt ?? this.lastUpdatedAt,
      lastLoadDurationMs: lastLoadDurationMs ?? this.lastLoadDurationMs,
      isRefreshing: isRefreshing ?? this.isRefreshing,
    );
  }
}

class LiveMarketBoardNotifier extends Notifier<LiveMarketState> {
  Timer? _timer;
  bool _inFlight = false;
  bool _disposed = false;

  @override
  LiveMarketState build() {
    _disposed = false;
    _timer?.cancel();
    _timer = null;

    final user = ref.watch(authProvider).value;
    ref.onDispose(() {
      _disposed = true;
      _timer?.cancel();
      _timer = null;
    });

    if (user != null) {
      Future.microtask(refresh);
      _timer = Timer.periodic(kMarketRefreshInterval, (_) => refresh());
    }

    return const LiveMarketState();
  }

  Future<void> refresh() async {
    if (_inFlight || _disposed) return;
    _inFlight = true;
    final sw = Stopwatch()..start();
    try {
      final marketRepo = ref.read(marketRepositoryProvider);
      final dio = ref.read(dioClientProvider).dio;

      MarketOverviewModel? parsedOverview;
      final boardFuture = marketRepo.getMarketBoard(exchange: 'ALL');
      final overviewFuture = dio
          .get<dynamic>(ApiEndpoints.marketOverview)
          .then((resp) {
            if (resp.data is Map) {
              parsedOverview = MarketOverviewModel.fromJson(
                Map<String, dynamic>.from(resp.data as Map),
              );
            }
          })
          .catchError((_) {});

      final results = await Future.wait<dynamic>([boardFuture, overviewFuture]);
      final fresh = results[0] as List<StockModel>;
      sw.stop();
      if (_disposed) return;
      state = state.copyWith(
        stocks: fresh.isNotEmpty ? fresh : state.stocks,
        overview: parsedOverview ?? state.overview,
        lastUpdatedAt: DateTime.now(),
        lastLoadDurationMs: sw.elapsedMilliseconds,
        isRefreshing: false,
      );
    } catch (_) {
      sw.stop();
      if (!_disposed && state.isRefreshing) {
        state = state.copyWith(isRefreshing: false);
      }
    } finally {
      _inFlight = false;
    }
  }
}

final liveMarketBoardProvider =
    NotifierProvider.autoDispose<LiveMarketBoardNotifier, LiveMarketState>(
      LiveMarketBoardNotifier.new,
    );

class DashboardData {
  final AccountModel account;
  final AssetModel assets;
  final List<PortfolioModel> portfolio;
  final List<StockModel> marketBoard;
  final List<AccountModel> accounts;

  DashboardData(this.account, this.assets, this.portfolio, this.marketBoard, this.accounts);
}

final dashboardProvider = FutureProvider.autoDispose<DashboardData>((ref) async {
  final user = ref.watch(authProvider).value;
  if (user == null) throw Exception('User not logged in');

  final accountRepo = ref.watch(accountRepositoryProvider);
  final accounts = await accountRepo.listAccounts();
  final selectedId = ref.watch(selectedAccountProvider);
  AccountModel? account;
  for (final candidate in accounts) {
    if (candidate.accountId == selectedId) {
      account = candidate;
      break;
    }
  }
  if (account == null) {
    for (final candidate in accounts) {
      if (candidate.accountType == 'CASH' && candidate.status == 'ACTIVE') {
        account = candidate;
        break;
      }
    }
  }
  if (account == null) throw StateError('Tài khoản CASH đang hoạt động không tồn tại.');
  if (selectedId != account.accountId) {
    ref.read(selectedAccountProvider.notifier).select(account.accountId);
  }
  final assets = await accountRepo.getAssets(account.accountId);
  final portfolio = await accountRepo.getPortfolio(account.accountId);
  final marketRepo = ref.watch(marketRepositoryProvider);
  List<StockModel> marketBoard;
  try {
    marketBoard = await marketRepo.getMarketBoard(exchange: 'ALL');
  } catch (_) {
    marketBoard = const <StockModel>[];
  }

  return DashboardData(account, assets, portfolio, marketBoard, accounts);
});
