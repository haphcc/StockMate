# StockMate System E2E Tests (Appium + UiAutomator2)

Bộ kiểm thử hệ thống tự động theo thiết kế Chương 2 (Mục 2.4 & 2.7) cho các kịch bản `E2E-APPIUM-01` .. `E2E-APPIUM-07`.

## 1. Điều kiện tiên quyết
1. PostgreSQL đang chạy và đã seed dữ liệu sạch (`alembic upgrade head` + `python scripts/seed_demo.py`).
2. FastAPI backend chạy trên cổng `8000` (để Android Emulator kết nối qua `http://10.0.2.2:8000`):
   ```powershell
   cd backend
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
3. Khởi động Android Emulator `stockmate_api34` và kiểm tra thiết bị (`adb devices` thấy `emulator-5554` ở trạng thái `device`):
   ```powershell
   emulator -avd stockmate_api34 -no-snapshot -no-boot-anim
   ```
4. Build APK debug (nếu vừa sửa code Flutter):
   ```powershell
   cd mobile
   flutter build apk --debug
   ```
5. Khởi động Appium Server (terminal riêng):
   ```powershell
   appium --port 4723
   ```

## 2. Chạy kiểm thử và xuất báo cáo
```powershell
python -m pytest tests/e2e_appium -v --html=reports/appium_report.html --self-contained-html --junitxml=reports/appium_junit.xml
```

Khi có ca lỗi, hook teardown tự động lưu ảnh chụp màn hình (`.png`), cây XML UI (`.xml`) và log thiết bị (`_logcat.txt`) vào `reports/e2e_appium/`.
