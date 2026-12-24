# Từ điển Việt cho AI (MCP)

## Cài đặt (cần Python 3.10 trở lên)

```bash
python -m venv .venv
```
Mac/Linux:
```bash
.venv/bin/pip install -r requirements.txt
```
Windows:
```bash
.venv\Scripts\pip install -r requirements.txt
```

## Dùng trên máy tính với Claude Desktop
Vào Settings → Developer → Edit Config, thêm đoạn dưới (đổi thành đường dẫn thật), rồi mở lại Claude Desktop:

```json
{
  "mcpServers": {
    "tu-dien-viet": {
      "command": "/duong/dan/tu-dien-viet/.venv/bin/python",
      "args": ["/duong/dan/tu-dien-viet/server.py"]
    }
  }
}
```
Windows: dùng `C:\\duong\\dan\\tu-dien-viet\\.venv\\Scripts\\python.exe`, nhớ viết hai dấu `\\`.

## Dùng trên web và điện thoại
1. Đưa thư mục lên nơi chạy được Docker và có HTTPS.
2. Đặt biến môi trường `MCP_KHOA` là chuỗi ngẫu nhiên từ 24 ký tự. Tạo bằng:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(24))"
   ```
3. Trong Claude, thêm connector tùy chỉnh với địa chỉ `https://ten-mien/MCP_KHOA/mcp` (thay bằng khóa thật).

Ai có địa chỉ này đều tra được kho, nên giữ kín như mật khẩu. Bản qua mạng mặc định chỉ đọc.
Muốn thêm từ từ xa, đặt `CHO_GHI=1` và trỏ `TUDIEN_DB` vào ổ lưu lâu dài, nếu không từ mới sẽ mất khi máy chủ khởi động lại.

## Thêm và sửa từ
- Khi chat (bản tại máy): "Lưu từ ... vào từ điển".
- Bằng Excel: xuất ra, sửa, rồi nạp lại (lưu dạng CSV UTF-8). Dùng Python trong `.venv`:
  ```bash
  python nap.py --xuat kho.csv
  ```
  ```bash
  python nap.py kho.csv
  ```
Nạp lại chỉ thêm và cập nhật; không xóa từ, và ô trống giữ giá trị cũ.
Các cột: `tu, loai, nghia, gan_nghia, sac_thai, ngu_canh, cau_mau, tranh`. Nhiều giá trị cách nhau bằng `;`.
`loai` là `từ sáo` thì `soi_bai` sẽ luôn nhắc thay.

## Kiểm tra
```bash
python kiem_tra.py
```
