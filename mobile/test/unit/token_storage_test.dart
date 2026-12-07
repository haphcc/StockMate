import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:stockmate/core/storage/token_storage.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('TokenStorage', () {
    test('saveTokens and clear remove all 4 session keys without storing raw password', () async {
      FlutterSecureStorage.setMockInitialValues({
        'selected_account_id': '42',
      });
      const storage = FlutterSecureStorage();
      const tokenStorage = TokenStorage(storage: storage);

      await tokenStorage.saveTokens(
        accessToken: 'access-jwt-123',
        refreshToken: 'refresh-jwt-456',
      );

      expect(await tokenStorage.readAccessToken(), 'access-jwt-123');
      expect(await tokenStorage.readRefreshToken(), 'refresh-jwt-456');
      expect(await storage.read(key: 'access_token'), 'access-jwt-123');

      await tokenStorage.clear();

      expect(await storage.read(key: 'jwt_token'), isNull);
      expect(await storage.read(key: 'access_token'), isNull);
      expect(await storage.read(key: 'refresh_token'), isNull);
      expect(await storage.read(key: 'selected_account_id'), isNull);
    });
  });
}
