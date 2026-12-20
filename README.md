# StockMate

Ứng dụng Flutter mô phỏng giao dịch chứng khoán Việt Nam; backend FastAPI, database PostgreSQL.

**Bắt đầu ở [START_HERE](docs/START_HERE.md).**

- [Kế hoạch 3 chặng](docs/PLAN.md): làm gì trước, làm gì sau.
- [Phân công 6 người](docs/TASK_ASSIGNMENT.md): ai làm phần nào, sửa file nào.
- [Bảng tiến độ](docs/WORK_BOARD.md): cập nhật việc đang làm.
- [Cài môi trường](docs/SETUP.md): chuẩn bị máy và chạy giao diện có sẵn.

---

## 1. Khởi tạo Cơ sở dữ liệu & Dữ liệu mẫu (TV1 — Phuoc đã hoàn thành)

Dành cho các thành viên (**LB, Tuệ, Sơn, Châu...**) khi mới tải project về:

### Bước 1: Khởi động PostgreSQL (Chọn 1 trong 2 cách)
* **Cách 1 (Dùng Docker - Khuyên dùng):**
  ```powershell
  docker compose up -d postgres
  ```
* **Cách 2 (Dùng PostgreSQL cài trên máy):**
  Tạo database tên `stock_exchange` trên PostgreSQL của bạn.

### Bước 2: Cấu hình biến môi trường
Vào thư mục `backend/` và copy file cấu hình mẫu (nếu chưa có):
```powershell
cd backend
copy .env.example .env
```
*(Mở file `backend/.env` để chỉnh sửa `POSTGRES_PASSWORD` và `DATABASE_URL` khớp với mật khẩu PostgreSQL máy bạn nếu không dùng mặc định).*

### Bước 3: Cài đặt thư viện Python backend
Từ thư mục `backend/`:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock.txt
```

### Bước 4: Tạo cấu trúc bảng và nạp dữ liệu mẫu
Từ thư mục `backend/`:
```powershell
alembic upgrade head
python scripts/seed_demo.py
```
> [!NOTE]
> * Lệnh `alembic upgrade head` sẽ tạo đầy đủ 9 bảng, 6 view, stored procedure T+2 và trigger khớp lệnh.
> * Lệnh `python scripts/seed_demo.py` sẽ nạp 90 mã cổ phiếu (đủ 30/30 mã VN30), 10 khách hàng và 13 tài khoản CASH/MARGIN.
> * **Mật khẩu đăng nhập demo của tất cả tài khoản:** `Matkhau@123` (đã hash Bcrypt thật).

---

## 2. Chạy ứng dụng Flutter Mobile (Frontend)

### Khởi chạy máy ảo `Medium_Phone` trên Desktop (chuẩn bị thuyết trình)
Mở PowerShell từ máy tính của bạn và chạy một trong hai lệnh sau:

* **Cách 1 (qua Flutter CLI — ngắn gọn):**
  ```powershell
  flutter emulators --launch Medium_Phone
  ```
* **Cách 2 (gọi trực tiếp Android SDK Emulator — không dùng snapshot cũ):**
  ```powershell
  & "$env:LOCALAPPDATA\Android\Sdk\emulator\emulator.exe" -avd Medium_Phone -no-snapshot -no-boot-anim
  ```

*(Nếu báo lỗi AVD đang bị khóa bởi tiến trình cũ, tắt tiến trình emulator cũ trước rồi chạy lại: `Get-Process -Name "qemu-system-x86_64","emulator" -ErrorAction SilentlyContinue | Stop-Process -Force`).*

### Mở ứng dụng ngay trên `Medium_Phone`
1. **Khởi động Backend API** (cổng `8000` để máy ảo kết nối qua `http://10.0.2.2:8000`):
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
2. **Mở app đã cài sẵn hoặc chạy từ source:**
   * APK debug mới nhất (`mobile\build\app\outputs\flutter-apk\app-debug.apk`) đã được build và cài sẵn (`vn.stockmate.stockmate`), bạn có thể bấm biểu tượng **StockMate** trên màn hình máy ảo hoặc chạy nhanh từ PowerShell:
     ```powershell
     & "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" shell monkey -p vn.stockmate.stockmate -c android.intent.category.LAUNCHER 1
     ```
   * Hoặc build & chạy trực tiếp ở chế độ dev từ thư mục gốc của repo:
     ```powershell
     cd mobile
     flutter pub get
     flutter run
     ```

---

## 3. Chạy các bộ kiểm thử (Tests)

### 3.1. Backend Unit Tests (`backend/tests/unit`)
> [!NOTE]
> Một số test trong `test_admin.py` và `test_trading.py` kết nối tới database PostgreSQL cấu hình trong `backend/.env` và dùng tài khoản demo (`bich.tran@gmail.com` / `Matkhau@123`).

Từ thư mục `backend/`:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests/unit -v
```

### 3.2. Backend Integration Tests (`backend/tests/integration`)
Bộ test này tạo database PostgreSQL tạm từ biến môi trường `TEST_DATABASE_URL` (nếu không đặt biến này, các test sẽ bị `SKIPPED`).

Từ thư mục `backend/`:
```powershell
cd backend
$env:TEST_DATABASE_URL = (Get-Content .env | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1) -replace '^DATABASE_URL=', '' -replace '^["'']|["'']$', ''
.\.venv\Scripts\python.exe -m pytest tests/integration -v
```

### 3.3. Mobile Flutter Tests (`mobile/test`)
Từ thư mục `mobile/`:
```powershell
cd mobile
flutter test
```

### 3.4. System E2E Tests (`tests/e2e_appium`)
Xem chi tiết tại [tests/e2e_appium/README.md](tests/e2e_appium/README.md). Cần chuẩn bị các thành phần sau (mở ở các terminal riêng):

1. **PostgreSQL** đang chạy và đã seed dữ liệu (`alembic upgrade head` + `python scripts/seed_demo.py`).
2. **FastAPI Backend** chạy trên cổng `8000`:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
3. **Build APK debug** (nếu vừa sửa code Flutter):
   ```powershell
   cd mobile
   flutter build apk --debug
   ```
4. **Android Emulator** đang chạy (`adb devices` hiển thị `device`):
   ```powershell
   $sdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
   & "$sdk\emulator\emulator.exe" -avd Medium_Phone -no-snapshot -no-boot-anim
   ```
5. **Appium Server** chạy trên cổng `4723` (cần export `ANDROID_HOME` và `ANDROID_SDK_ROOT`; trên PowerShell dùng `appium.cmd` nếu `appium.ps1` bị chặn ExecutionPolicy):
   ```powershell
   $sdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
   $env:ANDROID_HOME = $sdk
   $env:ANDROID_SDK_ROOT = $sdk
   $env:PATH = "$sdk\platform-tools;$env:PATH"
   appium.cmd --port 4723
   ```

Sau khi đủ 5 bước trên, chạy E2E tests từ thư mục gốc của repo:
```powershell
$sdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
$env:PATH = "$sdk\platform-tools;$env:PATH"
.\backend\.venv\Scripts\python.exe -m pytest tests/e2e_appium -v
```

*(Tùy chọn xuất báo cáo HTML & JUnit XML)*:
```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests/e2e_appium -v --html=reports/appium_report.html --self-contained-html --junitxml=reports/appium_junit.xml
```
