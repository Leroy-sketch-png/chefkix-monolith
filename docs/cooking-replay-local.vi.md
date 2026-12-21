# Kiểm tra gửi lại bài đăng nấu ăn (cục bộ)

Cần Windows PowerShell, JDK 21, Maven (`mvn`), MongoDB (`mongod`) trên PATH,
cache Maven đầy đủ cho chế độ offline và cổng 127.0.0.1:37230 còn trống.
Chạy một lệnh từ thư mục monolith:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/verify-cooking-replay.ps1
```

Script chỉ khởi động MongoDB riêng trên loopback, dừng khi xong và giữ lại
thư mục tạm để xem log. Không dùng dữ liệu thật, dịch vụ triển khai hay Kafka.
Test dùng controller, service, repository và bộ xử lý XP thật; chỉ thay thế
vận chuyển Kafka, kiểm duyệt và thông tin hiển thị. Hai yêu cầu tạo bài cùng
lúc phải cho một 201 và một 409; bỏ qua phần thân của 201 để mô phỏng mất
phản hồi sau khi ghi. Tra cứu đúng chủ sở hữu và phiên nấu, sau đó liên kết
đồng thời và gửi lại. Test chuyển chính sự kiện đã phát hai lần vào bộ xử lý XP.

Kỳ vọng: một bài đăng, phiên POSTED, pending XP = 0, XP liên kết = 35;
người nấu 100 -> 135, tác giả 10 -> 14. Hai lần liên kết đồng thời tạo hai
sự kiện LINKING_POST và hai CREATOR_BONUS; lần gửi lại không tạo thêm.
Mỗi sự kiện được giao hai lần vào bộ xử lý XP, tổng cộng 8 lượt, nhưng mỗi
người chỉ có một biên nhận XP tương ứng trong MongoDB. Test đọc lại bài đăng,
phiên và hồ sơ từ MongoDB. Ở chế độ trình duyệt tùy chọn, trình duyệt bỏ phản
hồi sau khi API tạo bài thành công; máy chủ không tự ngắt phản hồi. Đây là bằng
chứng tích hợp cục bộ, không phải bằng chứng về hệ thống đang chạy hay Kafka thực.

## Chạy cùng trình duyệt (hai cửa sổ PowerShell)

Dùng Windows, JDK 21, Maven 3.9, MongoDB 8 (`mongod` trên PATH), Node/npm
phù hợp với FE, Git và Chromium của Playwright. Cần cache Maven đầy đủ để
chạy offline; bước chuẩn bị có thể tải mã và gói công khai từ GitHub/npm và
Playwright. Cổng 37230 và 3217 phải trống. Không cần tài khoản, khóa hay dịch
vụ staging. Hai cửa sổ phải dùng cùng thư mục tạm mới.

**Cửa sổ A:** Dán khối này. Ghi lại đường dẫn `Root` được in ra; mở cửa sổ B
ngay khi thấy nó. Script giữ MongoDB riêng trong `try/finally` và chỉ dừng
tiến trình do nó tạo. Không xóa thư mục tạm tự động.

```powershell
$ErrorActionPreference = 'Stop'
function Run-Checked([scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Lệnh thất bại: $LASTEXITCODE" }
}
$root = Join-Path ([IO.Path]::GetTempPath()) ('chefkix-join-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
Write-Host "Root: $root"
Run-Checked { git clone https://github.com/Leroy-sketch-png/chefkix-monolith.git "$root/mono" }
Run-Checked { git -C "$root/mono" switch --detach 88ca4d295b087be0a1ec2fb394da7bc99f25efe4 }
Run-Checked { git clone https://github.com/Leroy-sketch-png/chefkix-fe.git "$root/fe" }
Run-Checked { git -C "$root/fe" switch --detach 8c8193bff5b1102dfa2eb0d19d35a3d81fa5efd6 }
Push-Location "$root/fe"
try {
    Run-Checked { npm.cmd ci --no-audit --no-fund }
    Run-Checked { node node_modules/@playwright/test/cli.js install chromium }
} finally { Pop-Location }

if (Get-NetTCPConnection -State Listen -LocalPort 37230,3217 -ErrorAction SilentlyContinue) {
    throw 'Cổng 37230 hoặc 3217 đang được dùng; không dừng tiến trình khác.'
}
$data = Join-Path $root 'mongo-data'
$bridge = Join-Path $root 'bridge.json'
New-Item -ItemType Directory -Path $data | Out-Null
$mongo = (Get-Command mongod -ErrorAction Stop).Source
$process = $null
try {
    $process = Start-Process -FilePath $mongo -ArgumentList @(
        '--bind_ip', '127.0.0.1', '--port', '37230',
        '--dbpath', ('"{0}"' -f $data), '--logpath', ('"{0}"' -f (Join-Path $data 'mongod.log'))
    ) -WindowStyle Hidden -PassThru
    $deadline = (Get-Date).AddSeconds(30)
    do {
        Start-Sleep -Milliseconds 300
        $listener = Get-NetTCPConnection -State Listen -LocalPort 37230 -ErrorAction SilentlyContinue
    } until (($listener -and $listener.OwningProcess -eq $process.Id) -or $process.HasExited -or (Get-Date) -gt $deadline)
    if (!$listener -or $listener.OwningProcess -ne $process.Id) { throw 'MongoDB không khởi động.' }
    Push-Location "$root/mono"
    try {
        Run-Checked { mvn.cmd -o -q -pl application -am '-Dtest=CookingReplayMongoIntegrationTest,LoopbackMvcBridgeTest' '-Dsurefire.failIfNoSpecifiedTests=false' '-DcookReplayMongoPort=37230' "-Dmission230BridgeFile=$bridge" test }
    } finally { Pop-Location }
} finally {
    if ($process -and !$process.HasExited) {
        Stop-Process -Id $process.Id
        $process.WaitForExit()
    }
    Write-Host "Giữ dữ liệu và log tại $root"
}
```

**Cửa sổ B:** Nhập đúng `Root` của A. Chạy một lần; chờ tệp bridge xuất hiện.
Nếu B lỗi, A sẽ hết thời gian chờ sau 180 giây và dừng MongoDB riêng.
Playwright tự quản lý và dừng máy chủ Next.js của lần chạy này.

```powershell
$ErrorActionPreference = 'Stop'
$root = Read-Host 'Root từ cửa sổ A'
$bridge = Join-Path $root 'bridge.json'
$deadline = (Get-Date).AddMinutes(30)
while (!(Test-Path $bridge) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 500 }
if (!(Test-Path $bridge) -or (Test-Path "$bridge.done")) { throw 'Không có bridge mới.' }
$oldBridge = $env:MISSION230_BRIDGE_FILE
$oldTelemetry = $env:NEXT_TELEMETRY_DISABLED
$env:MISSION230_BRIDGE_FILE = $bridge
$env:NEXT_TELEMETRY_DISABLED = '1'
Push-Location "$root/fe"
try {
    node node_modules/@playwright/test/cli.js test --config=playwright.cook-post-recovery.config.ts
    if ($LASTEXITCODE -ne 0) { throw "Playwright thất bại: $LASTEXITCODE" }
} finally {
    Pop-Location
    $env:MISSION230_BRIDGE_FILE = $oldBridge
    $env:NEXT_TELEMETRY_DISABLED = $oldTelemetry
}
```

Kỳ vọng B: 1 test đạt; A: Maven thành công. FE bỏ phản hồi trình duyệt **sau**
khi nhận 2xx từ API loopback, rồi ghi `.done` sau khi hai tab đối soát. A đọc
lại MongoDB và giao lại từng sự kiện thực đã phát hai lần qua bộ xử lý XP.
Số sự kiện liên kết khi chạy hai tab có thể là 1 hoặc 2; mỗi loại có cùng số
lượng, một bài đăng, XP cuối vẫn là 135 và 14. Nếu cần chạy lại, tạo `Root`
mới ở A; không dùng lại bridge hoặc dữ liệu của lần trước.
