# Space Invaders (Pygame)

Game bắn phi thuyền phong cách arcade viết bằng **Python + Pygame**: đội hình alien kinh điển kết hợp boss, UFO, power-up, alien lao xuống và chế độ chơi vô hạn sau khi phá đảo.

![Ảnh chơi thử](screenshot.png)

## Tính năng

- **Đội hình alien** (wave thường 5–6 hàng × 11 cột): càng ít quân càng lao nhanh, chạm mép thì đổi hướng và tụt xuống; chạm đáy hoặc đè lên tàu là thua.
- **Boss** xuất hiện mỗi 3 wave (wave 3, 6, 9, …) cùng 2 hàng alien hộ vệ: thanh máu riêng, bắn loạt 5 đạn toả nhiều hướng, rơi 2 power-up khi bị hạ.
- **UFO** bay ngang mép trên, bắn trúng được 50–300 điểm.
- **Raider**: từ wave 2, thỉnh thoảng một alien tách hàng lao xuống bám theo tàu và bắn trả; hạ được tính điểm gấp đôi.
- **4 loại power-up** rơi từ alien (tỉ lệ 12%): bắn nhanh, khiên, thêm mạng, siêu bom.
- **Vượt wave 10** để hiện màn hình chiến thắng, sau đó chơi tiếp vô hạn; kỷ lục điểm cao tự lưu.
- Cửa sổ kéo giãn được, F11 bật/tắt toàn màn hình, M tắt/bật âm thanh, P/Esc tạm dừng.

## Cài đặt và chạy

```bash
pip install -r requirements.txt
python main.py
```

Yêu cầu: Python 3.8+ và Pygame 2.1+. Không cần mạng, không cần tài nguyên ngoài (xem phần Ghi chú).

## Điều khiển

| Phím | Chức năng |
|---|---|
| ← / → hoặc A / D | Di chuyển tàu |
| Space (giữ để bắn liên tục) | Bắn |
| ↑ / ↓ hoặc W / S | Chọn trong menu |
| Enter / Space | Xác nhận |
| P / Esc | Tạm dừng (trong game) · Esc: quay lại (trong menu) |
| R | Chơi lại ngay ở màn hình thua |
| M | Tắt/bật âm thanh |
| F11 | Bật/tắt toàn màn hình |

## Điểm số và power-up

| Đối tượng | Điểm |
|---|---|
| Alien hàng trên / giữa / dưới | 30 / 20 / 10 |
| Raider (lao xuống) | Gấp đôi |
| UFO | 50–300 |
| Boss | 500 |

| Power-up | Nhận biết | Hiệu ứng |
|---|---|---|
| Bắn nhanh | Ô xanh dương có tia sét (chữ `R`) | Hồi chiêu 0,30s → 0,12s trong 8 giây |
| Khiên | Ô xanh lá có hình khiên (chữ `S`) | Đỡ 1 phát đạn, duy trì tối đa 10 giây |
| Thêm mạng | Viên thuốc xanh lá (chữ `+`) | +1 mạng, tối đa 5 mạng |
| Siêu bom | Ô đỏ (chữ `B`) | Xoá toàn bộ alien và đạn địch trên màn hình; boss mất 5 HP |

Chữ trong ngoặc là ký hiệu khi chạy ở chế độ sprite pixel dự phòng (không có ảnh Kenney).

## Mẹo chơi nhanh

- Giữ Space và di chuyển ngang theo cột alien còn lại để bắn liên tục; tối đa 4 viên đạn cùng lúc trên màn hình.
- Khiên chỉ đỡ 1 phát — để dành lúc boss bắn loạt 5 đạn.
- Siêu bom rất hợp khi đội hình đã tụt thấp hoặc wave boss còn nhiều alien.
- Đủ 5 mạng thì power-up mạng ngừng rơi (đổi thành bắn nhanh), không sợ phí.

## Ghi chú kỹ thuật

- **Đồ họa**: dùng bộ sprite **Space Shooter** của [Kenney](https://www.kenney.nl) (giấy phép CC0, xem `assets/kenney/license.txt`). Nếu thiếu hoặc hỏng bất kỳ file nào trong `assets/kenney/`, game tự chuyển sang sprite pixel-art vẽ bằng code.
- **Âm thanh**: nhạc nền và hiệu ứng được tổng hợp hoàn toàn bằng code, lưu thành `assets/*.wav`; file nào thiếu/hỏng sẽ được sinh bù đúng file đó. Nhạc nền phát khi vào game, tự dừng khi tạm dừng/thua.
- **Kỷ lục**: lưu trong `highscore.txt` cạnh mã nguồn (tự tạo khi chạy, đã nằm trong `.gitignore`).

## Test

```bash
python smoke_test.py
```

Chạy headless (SDL dummy driver): không cần cửa sổ, không cần loa, không đụng tới `highscore.txt` thật. Test kiểm tra menu, vòng chơi, hồi chiêu, boss, power-up, chữ bay, khiên, nhạc nền, lưu kỷ lục, âm thanh sinh bù và chế độ sprite dự phòng. Kết thúc bằng dòng `SMOKE OK - tất cả test đều đạt`.

## Cấu trúc thư mục

```
main.py           Điểm vào (python main.py)
game.py           Vòng lặp game, trạng thái, va chạm, HUD, phần vẽ
sprites.py        Tàu, đạn, alien, boss, UFO, power-up, hạt nổ
menu.py           Các màn menu điều hướng bằng phím
assets.py         Nạp sprite (Kenney hoặc fallback) + tổng hợp âm thanh
settings.py       Thông số cân bằng và cấu hình
smoke_test.py     Test tự động chạy headless
requirements.txt  Phụ thuộc (pygame)
screenshot.png    Ảnh minh họa dùng trong README
assets/           Âm thanh .wav + thư mục kenney/ (sprite CC0)
```
