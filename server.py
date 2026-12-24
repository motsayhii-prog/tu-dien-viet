"""Máy chủ MCP từ điển tiếng Việt.

python server.py          chạy tại máy (stdio)
python server.py --http   chạy qua mạng, cần đặt biến MCP_KHOA
"""
import os
import re
import sys
from contextlib import closing

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

import kho

HTTP = "--http" in sys.argv
# Qua mạng mặc định chỉ đọc; đặt CHO_GHI=1 để cho phép thêm từ.
CHO_GHI = not HTTP or os.environ.get("CHO_GHI") == "1"

mcp = MCPServer(
    "tu-dien-viet",
    instructions=(
        "Kho từ vựng tiếng Việt kèm sắc thái và ngữ cảnh. Khi viết hoặc sửa bài tiếng Việt: "
        "(1) gọi goi_y_tu với chủ đề trước khi viết; (2) viết xong gọi soi_bai, thay từ lặp và từ sáo; "
        "(3) chỉ chọn từ đúng sắc thái, xem cột 'tranh'; giữ câu tự nhiên, không nhồi từ hoa mỹ. "
        "Kho không có từ nào thì dùng vốn từ sẵn có, đừng nói là kho có."
    ),
)


@mcp.tool()
def tra_tu(tu: str) -> dict:
    """Tra nghĩa, từ gần nghĩa, sắc thái, câu mẫu của một từ hay cụm từ. Gõ không dấu cũng được."""
    return kho.tra(tu)


@mcp.tool()
def goi_y_tu(chu_de: str, so_luong: int = 12) -> list[dict]:
    """Gợi ý từ ngữ theo chủ đề hoặc ngữ cảnh, ví dụ 'áo dài Tết', 'chất liệu vải'. Gọi trước khi viết bài."""
    return kho.goi_y(chu_de, so_luong)


@mcp.tool()
def tim_thanh_ngu(chu_de: str, so_luong: int = 8) -> list[dict]:
    """Tìm thành ngữ, tục ngữ hợp chủ đề, ví dụ 'giá cả', 'cưới', 'lời chúc Tết'."""
    return kho.goi_y(chu_de, so_luong, chi_thanh_ngu=True)


@mcp.tool()
def soi_bai(bai_viet: str) -> dict:
    """Soi bài đã viết: liệt kê từ bị lặp, từ sáo và gợi ý từ thay thế. Gọi sau khi viết xong."""
    return kho.soi(bai_viet)


if CHO_GHI:

    @mcp.tool()
    def them_tu(
        tu: str,
        nghia: str = "",
        loai: str = "",
        gan_nghia: str = "",
        sac_thai: str = "",
        ngu_canh: str = "",
        cau_mau: str = "",
        tranh: str = "",
    ) -> dict:
        """Lưu từ mới hoặc bổ sung từ đã có. Chỉ dùng khi người dùng yêu cầu lưu.

        loai: từ, cụm từ, thành ngữ, tục ngữ, từ sáo. gan_nghia và ngu_canh cách nhau bằng dấu chấm phẩy.
        Ô để trống sẽ giữ nguyên giá trị cũ.
        """
        muc = dict(tu=tu, nghia=nghia, loai=loai, gan_nghia=gan_nghia, sac_thai=sac_thai,
                   ngu_canh=ngu_canh, cau_mau=cau_mau, tranh=tranh)
        with closing(kho.mo()) as db, db:
            kho.luu(db, muc)
        return kho.tra(tu)


def main() -> None:
    if not kho.tat_ca():
        kho.nap_csv(kho.THU_MUC / "tu_vung.csv")
    if not HTTP:
        mcp.run()
        return
    # Bỏ khoảng trắng và dấu ngoặc kép hay bị dính khi dán khóa vào trang cài đặt.
    khoa = os.environ.get("MCP_KHOA", "").strip().strip("\"'").strip()
    if not khoa:
        sys.exit("LỖI: chưa có biến môi trường MCP_KHOA (hoặc đang để trống). Kiểm tra lại tên biến và giá trị.")
    if len(khoa) < 24:
        sys.exit(f"LỖI: MCP_KHOA mới có {len(khoa)} ký tự, cần ít nhất 24.")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", khoa):
        sys.exit("LỖI: MCP_KHOA có ký tự không dùng được. Chỉ dùng chữ không dấu, số, dấu - hoặc _, viết liền.")
    import uvicorn

    app = mcp.streamable_http_app(
        streamable_http_path=f"/{khoa}/mcp",
        stateless_http=True,
        # Đường dẫn bí mật đã chặn người lạ; tên miền do nơi thuê máy chủ cấp nên không cố định được.
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    # Tắt nhật ký truy cập vì đường dẫn chứa khóa.
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), access_log=False)


if __name__ == "__main__":
    main()
