# HANDOFF — Quant App

**Cập nhật**: 2026-12-02 · **Repo**: https://github.com/congapro60-dev/quant-app · **Branch chuẩn**: `master` · **Production**: https://quant-app-nnqcr8uwb6mjyonxod8nzu.streamlit.app

Luật làm việc trong repo: `AGENTS.md` (Reboot phải xin phép, deployed khác verified, nội dung pháp lý phải có nguồn).

**Sự cố 27/11/2026 (đã khôi phục, commit 191b921, deploy 07:13 UTC):** Streamlit Cloud báo "Error installing requirements" vì vnstock 4.x và vnstock_ezchart ngừng xác thực từ 10/11/2026 (thông báo của vnstocks.com) và PyPI cách ly gói vnstock. Không phải lỗi code. Bản khôi phục bỏ vnstock khỏi requirements, giữ numpy<2.3 và pandas<3 như trước; `data_loader.py` báo lỗi nguồn khi không có `Quote`. Đã kiểm: cài đúng 68 gói không có vnstock; ngày 28/11 đánh thức app và giao diện chính chạy; pytest 1054 đạt, 5 bỏ qua. Lúc deploy có một lỗi ASGI phía máy chủ một lần, chưa xác định nguyên nhân; theo dõi thêm. Chưa có dữ liệu thị trường trực tiếp đến khi có khoá Open API thế hệ 6 (xem mục 2). Ứng dụng ngủ khi vắng người: bấm "Yes, get this app back up" để đánh thức.

## 1. Trạng thái hiện tại

App Streamlit dạy tài chính cho học sinh THPT và sinh viên; đích của dự án là học sinh đầu tư thật số vốn nhỏ qua MoMo dưới sự kiểm soát của gia đình. Đã có: lộ trình 11 bài THPT + 6 bài đại học, phòng học thống kê, danh mục mô phỏng, tab MoMo, tài khoản tự đăng ký Firebase, GV xem điểm.

Đợt 01–02/11/2026, sau QA tổng hợp hai phiên OpenCode và Codex:

- **Nút "Đi làm bài Đầu vào" đã sửa.** `st.rerun()` nằm trong `on_click` là no-op, nên nút chỉ rerun riêng dialog và đứng ở bước 4/4. Giờ xử lý trong thân dialog; đích đến đi qua `request_navigation` / `apply_pending_navigation`. Kiểm trên Edge qua Playwright (local), 2/2 lần.
- **Vốn ảo 0–500 triệu, mặc định 5 triệu, mua được lô lẻ.** Vốn 0 thì tắt nút khởi tạo vì `PortfolioLedger` từ chối 0; `portfolio.py` không đổi.
- **Mã mời giáo viên dùng một lần** chống giả danh, do Rules kiểm, không cần quyền quản trị. Tạo mã: `tools/teacher_invites.py`.
- **Test Rules chạy thật lần đầu**: `tools/run_rules_tests.py`.
- **Rules production đã deploy 02/11/2026**; smoke trên Firebase thật 7/7 (mã bịa bị chặn, dùng lại bị chặn, HS không đọc được mã), dữ liệu thử đã dọn. 3 mã mời đầu tiên nằm trong `~/.quant-app-classroom/teacher-invites-20261102-085158.json`.
- **Thẻ Hướng dẫn** (`user_guide.py`): các bước cho HS, GV, bản đồ chức năng sinh từ `FEATURES`, câu hỏi thường gặp. Đổi tên nút mà quên sửa hướng dẫn thì `tests/test_user_guide.py` đỏ.
- **Quên mật khẩu**: hướng dẫn ở form đăng nhập (`account_help.FORGOT_PASSWORD_STEPS`). Chủ dự án đã chọn KHÔNG đưa khoá quản trị lên app; không ai đặt lại được mật khẩu. Điểm nằm trong trình duyệt nên đăng ký lại trên cùng máy không mất.

- **Giao diện sáng/tối** (`theme_ui.py`, `[theme.light]`/`[theme.dark]` trong config): theo thiết bị, đổi ở menu ⋮ → Settings → Theme.
- **Trọng số âm** (bán khống) được nhận ở công cụ danh mục trong thẻ Ôn thi, cần cho đề có W âm. Trợ lý học tập `safe_ai_tools.py` vẫn từ chối W âm.

- **Web khớp EViews 4:** `eviews_emulator.py` dùng ADF trễ 4 có hệ số chặn, giá trị tới hạn MacKinnon, AIC/SC theo quan sát, thêm `SMPL`, `COV`. `tests/test_eviews_parity.py` khoá theo số đọc từ EViews thật; đổi công thức mà lệch là đỏ.
- **Sai số chuẩn White `LS(H)`** (commit 7a3696b, 05/11, đã chạy trên production): HC1 với p-value theo phân phối t, khớp EViews 4 ở ảnh VIC (SE 0,001399 và 0,191825; F 44,570762). Menu Chọn nhanh có ô "Sai số chuẩn White". Test: `test_ls_h_*` trong `tests/test_eviews_parity.py`.
- **Markowitz đọc tệp Excel đã nạp ở thẻ EViews** (commit 7a3696b, 05/11, đã chạy trên production): chọn nguồn ngay trong tab Markowitz, chọn cột giá, năm hóa 252 phiên. Có tùy chọn **bán khống**, mỗi tỷ trọng trong [−100%; +100%]; mặc định vẫn chỉ mua. Khi bán khống bật và mọi mã đơn lẻ ≤ rf, vẫn xét tổ hợp dài-ngắn trước khi chọn tiền mặt (sửa 05/11 sau review; trước đó lối tắt tiền mặt bỏ qua tổ hợp này). Trên VIC, REE, STB (150 phiên đầu): chỉ mua, Max Sharpe là VIC 100%; có bán khống, Max Sharpe là VIC 100%, REE 79,04%, STB −79,04%. Trọng số âm vẽ bằng cột thay vì bánh tròn. Test: `tests/test_markowitz_short.py` và `test_markowitz_tab_can_use_the_excel_sheet_loaded_in_eviews` trong `tests/test_app_smoke.py`.
- **Nhận xét EViews** (05/11, cùng commit đưa lên master): `eviews_commentary.py` diễn giải LS, LS(H) và ADF theo năm bước: dữ liệu có dừng không, mô hình có đáng tin không (chẩn đoán), giải thích được bao nhiêu (R², F, sai số), hệ số nói gì (β, C), rồi kết luận. Hồi quy có dấu hiệu giả mạo thì không ra quyết định từ β, C, R². Bảng từ khóa cho người mới nằm trong thanh mở rộng. Test: `tests/test_eviews_commentary.py` và `test_eviews_typed_command_shows_commentary_in_the_app` trong `tests/test_app_smoke.py`.

## 2. Đang dở / đừng đụng

- **02/12:** khung tải tệp lên đầu thẻ Lịch sử giá, ghi rõ phân tích theo mã và giá trong phiên đang tạm tắt, thẻ EViews có nút dùng lại tệp đã tải. Test đầy đủ 1068 đạt, 5 bỏ qua, thêm 1 test nút EViews (tệp test_price_file 15 đạt). **verified production 02/12** (bản `9267fd7`, không Reboot): thấy khung tải tệp và hai dòng báo tạm tắt, không có exception; nút EViews chỉ kiểm bằng test. Thư xin phép FHSC đã gửi 02/12 từ Gmail cá nhân của chủ app, chờ trả lời.
- **Phân tích từ tệp (29/11):** khi chưa có nguồn trực tuyến, thẻ Lịch sử giá nhận CSV/Excel (`price_file.py`, test `tests/test_price_file.py`) và chạy cùng đường phân tích SIM/Markowitz. Pytest 1067 đạt, 5 bỏ qua; đã bấm thử local. **verified production 29/11** sau khi push `0703186`, không Reboot: tải tệp thử 150 phiên, phân tích ra bảng và biểu đồ, không có exception. Câu chữ mới trong `data_status_ui.py` chỉ hiện sau khi tiến trình Cloud nạp lại module.
- **Việc dở Toán 11 / học liệu:** đã sao vào nhánh local `wip/toan11-va-hoc-lieu-20261129` (chưa push, chưa QA); bản trong thư mục làm việc giữ nguyên.
- **Nguồn FHSC:** đã soạn thư xin phép, chủ app tự gửi; chờ trả lời bằng văn bản trước khi làm thế hệ 6 cho app công khai.
- **vnstock thế hệ 6 chưa làm (chặn dữ liệu trực tiếp).** Cần khoá Open API của một nguồn: SSI (developers.ssi.com.vn), DNSE (developers.dnse.com.vn), FHSC (developers.fhsc.com.vn), TCBS (developers.tcbs.com.vn). Khi có khoá: cài `vnstock>=6.0.0,<7` và `vnstock-oapi` từ `--extra-index-url https://vnstocks.com/api/packages`; đổi `Quote(...).history` (quanh dòng 690) và `Quote(...).intraday` (quanh dòng 1265) trong `data_loader.py` sang API thế hệ 6. Lưu ý: thứ tự dòng đảo chiều, cột `time` có múi giờ, `volume` đổi sang `Int64`. Khoá đặt trong Secrets của Streamlit Cloud, không đưa vào repo.

- **Nhận xét EViews chưa kiểm trên production.** Bản mới chạy khi app được đánh thức (nếu đang ngủ) hoặc sau Reboot (cần duyệt riêng). Sau đó kiểm UI bằng lệnh gõ tay `LS(H) R_VIC C R_VNINDEX`.
- **Đã đưa lên master 05/11** (commit 7a3696b). Production đã chạy code mới, kiểm UI ngày 05/11, không Reboot. Các thay đổi chưa commit khác trong repo (`learning_ui.py`, `stats_classroom.py`, hai file test của chúng, `docs/`, `tools/`, `outputs/`) không thuộc nhóm này, chưa commit và chưa đưa lên.
- **Trạng thái production 02/11:** thẻ Hướng dẫn, nền sáng, trọng số âm và "Quên mật khẩu?" đều `verified` trên UI production. **Reboot 02/11/2026 18:12:54 (+07), chủ dự án duyệt trong chat**, vì bộ giả lập EViews bản cũ còn trong bộ nhớ. Sau Reboot, ADF, R², AIC/SC, White, BG, RESET của VIC, REE, STB đọc trên production đều khớp EViews.
- `docs/thiet_ke_onboarding.html` chưa track, cố ý để đó.
- Luồng bấm nút nộp bài của HS tự đăng ký chưa chạy trọn trên trình duyệt; đã phủ bằng AppTest và smoke Firebase thật ngày 29/10.

## 3. Cái sắp cắn người sau

- **Streamlit Cloud: app đang ngủ** sẽ dậy với code mới nhất khi có người đánh thức. Đã thấy 05/11: push xong, đánh thức app thì có tính năng mới, không cần Reboot. App đang chạy thì vẫn cần Reboot để nạp module mới.
- **Java không đọc được đường dẫn tiếng Việt**: `firebase emulators:exec` chạy thẳng trong repo sẽ chết lúc khởi động. Luôn dùng `tools/run_rules_tests.py`.
- **`pytest` thường tự bỏ qua test Rules** (skip khi thiếu `FIRESTORE_EMULATOR_HOST`). Xanh không có nghĩa Rules đúng. Đổi `firestore.rules` thì phải chạy công cụ trên. Có một lần đỏ không rõ nguyên nhân trong 6 lần chạy ngày 01/11 (log bị ghi đè), chưa tái hiện được.
- **Streamlit Cloud kéo code mới mà KHÔNG khởi động lại tiến trình; module cũ vẫn trong bộ nhớ.** Module mới đọc hằng số vừa thêm vào module cũ ngay lúc import sẽ làm sập cả trang tới khi Reboot (đã xảy ra 02/11, `dce3183`, sửa bằng `4ec46c0`). Test local không bắt được vì luôn khởi động mới. Hằng số dùng lúc import thì đặt trong module mới.
- **Không gọi `st.rerun()` trong `on_click`**: Streamlit bỏ qua và test giả lập `st.rerun` vẫn xanh. Nút trong `st.dialog` cần rerun toàn app thì viết `if st.button(...)`. `test_tour_exit_buttons_are_not_callbacks` chặn việc này cho nút tour.
- **AI dùng chung bật mặc định, không giới hạn lượt, không cần đăng nhập** (`app.py`, `SHARED_PROVIDER_OPTION`). Chủ dự án chủ động chọn mở cho mọi người; tiêu hao hạn mức thì xem lại đây.
- **Tour đôi khi không hiện ở phiên đầu trên server vừa bật** (gặp 2 lần local khi máy tải nặng, tour thường hiện sau khoảng 30 giây). Chưa rõ nguyên nhân, không chặn việc dùng app.
- **App ngủ khi không có người vào**: màn hình "Zzzz" tiếng Anh, đánh thức khoảng 20 giây. Mở link 5–10 phút trước giờ học.
- **Python của app khoá lúc deploy trên Cloud** (phải là 3.12). `vnstock_ezchart>=1.0.2` chặn `numpy<2.3`, không có wheel cho 3.14. Đừng nới ràng buộc numpy.
- **Đường dẫn tiếng Việt**: dùng junction `C:\Users\ADMIN\quant-app-link` hoặc đường dẫn 8.3 khi thao tác file; PowerShell 5.1 và cmd đọc sai.
- **Thông tin MoMo/CVS chỉ đúng ở ngày đọc** (25/10/2026). Điều kiện 18 tuổi lấy từ blog chính chủ không ghi ngày; muốn chắc phải gọi CVS.

## 4. Lệnh nghiệm thu

```powershell
$env:PYTHONIOENCODING='utf-8'; cd C:\Users\ADMIN\quant-app-link
C:\Users\ADMIN\.venv\Scripts\python.exe -m pytest -q --ignore=smoke_test.py   # khoảng 14 phút
C:\Users\ADMIN\.venv\Scripts\python.exe tools\run_rules_tests.py              # 4 test Rules trên emulator
firebase.cmd deploy --only firestore:rules --project quant-app-classroom-20261026   # sau khi đổi Rules
curl.exe -s https://quant-app-nnqcr8uwb6mjyonxod8nzu.streamlit.app/_stcore/health   # "ok"
```

Tạo mã mời giáo viên (mã ghi vào tệp riêng trong `~/.quant-app-classroom`, không in ra màn hình):

```powershell
C:\Users\ADMIN\.venv\Scripts\python.exe tools\teacher_invites.py create --count 3 --note "GV truong X"
```

## 5. File/khái niệm cốt lõi

- `app.py` — entrypoint; `workspace_ui.py` — điều hướng, tour; `learning_ui.py` — bài học, nhật ký.
- `curriculum.py`, `curriculum_university.py` — bài học; `stats_classroom.py` — phòng học thống kê.
- `investment_ui.py` + `portfolio.py` — danh mục mô phỏng; giá bảng là nghìn VND, ledger là VND.
- `firebase_classroom.py` + `firestore.rules` — REST bằng ID token, Rules là lớp bảo vệ duy nhất.
- `classroom_self*.py`, `account_ui.py` — tài khoản tự đăng ký, nút tài khoản góc phải.
- `momo_guide.py`, `provider_directory.py`, `readiness_gate.py` — nội dung pháp lý, phải có nguồn.

## 6. Lịch sử

- **Reboot production 15/12/2026 17:49 (+07), chủ dự án duyệt trong chat.** Commit `845bb01` (`Them lien ket bang xep hang Vietstock`) đã push lên `master`; app live tải bình thường sau Reboot. Guest mở thẻ bị chặn đúng auth gate; nút bảng xếp hạng đã được kiểm thử bằng AppTest và nằm trong luồng HS/GV đăng nhập.

- **Bật luồng Cuộc đua lớp học 15/12/2026 17:01 (+07).** Đã thêm `[class_race] enabled = true` vào Secrets Streamlit Cloud, giữ nguyên secret cũ. Guest bị chặn đúng yêu cầu; HS/GV đã đăng nhập mới vào được kế hoạch, nút Vietstock, ghi kết quả và luồng phiếu JSON cục bộ.

- **Reboot production 15/12/2026 16:23 (+07), chủ dự án duyệt trong chat.** Commit `2fa0455` (`Khoa du lieu cuoc dua theo tai khoan`) đã push lên `master`; UI production tải thành công và hiển thị cờ an toàn “Cuộc đua lớp học đang ở chế độ chuẩn bị. Chưa mở cho học sinh dùng production.” Feature vẫn tắt mặc định (`class_race.enabled = false`).

Các phiên trước: xem `docs/HANDOFF-ARCHIVE.md` và `git log`.
