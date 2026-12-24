"""Kiểm tra qua giao thức MCP thật, dùng kho tạm. Chạy: python kiem_tra.py"""
import asyncio, json, os, secrets, socket, subprocess, sys, tempfile, time
from pathlib import Path

from mcp import Client, StdioServerParameters

GOC = Path(__file__).resolve().parent


async def goi(c, ten, **kw):
    r = await c.call_tool(ten, kw)
    assert not r.is_error, r
    d = r.structured_content
    if d is None:
        return json.loads(r.content[0].text)
    return d["result"] if set(d) == {"result"} else d


async def chay(tam):
    env = {**os.environ, "TUDIEN_DB": f"{tam}/a.db"}
    async with Client(StdioServerParameters(command=sys.executable, args=[str(GOC / "server.py")], env=env)) as c:
        print("Công cụ:", [t.name for t in (await c.list_tools()).tools])
        assert (await goi(c, "tra_tu", tu="Thướt tha"))["tim_thay"]
        assert (await goi(c, "tra_tu", tu="do tham"))["ket_qua"][0]["tu"] == "đỏ thắm"
        assert not (await goi(c, "tra_tu", tu="xyz"))["tim_thay"]
        print("Gợi ý 'áo dài Tết':", [m["tu"] for m in await goi(c, "goi_y_tu", chu_de="áo dài Tết")])
        print("Gợi ý 'chat lieu vai':", [m["tu"] for m in await goi(c, "goi_y_tu", chu_de="chat lieu vai")])
        print("Thành ngữ 'giá cả':", [m["tu"] for m in await goi(c, "tim_thanh_ngu", chu_de="giá cả")])
        s = await goi(c, "soi_bai", bai_viet="Siêu phẩm áo dài đẹp, dáng đẹp, màu đẹp. Vải mềm mại.")
        print("Soi bài:", s)
        assert s["tu_lap"][0]["so_lan"] == 3 and s["tu_sao"][0]["tu"] == "siêu phẩm"
        await goi(c, "them_tu", tu="lụa là", nghia="hàng tơ lụa", ngu_canh="vải")
        r = await goi(c, "them_tu", tu="lụa là", sac_thai="văn chương")
        assert r["ket_qua"][0]["nghia"] == "hàng tơ lụa" and r["ket_qua"][0]["sac_thai"] == "văn chương"

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); cong = s.getsockname()[1]
    khoa = secrets.token_urlsafe(24)
    env |= {"TUDIEN_DB": f"{tam}/b.db", "PORT": str(cong), "MCP_KHOA": khoa}
    p = subprocess.Popen([sys.executable, str(GOC / "server.py"), "--http"], env=env)
    try:
        for _ in range(100):
            try: socket.create_connection(("127.0.0.1", cong), 1).close(); break
            except OSError: time.sleep(0.1)
        async with Client(f"http://127.0.0.1:{cong}/{khoa}/mcp") as c:
            assert "them_tu" not in [t.name for t in (await c.list_tools()).tools]
            assert (await goi(c, "tra_tu", tu="nền nã"))["tim_thay"]
        import urllib.request, urllib.error
        try: urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{cong}/mcp"); raise AssertionError
        except urllib.error.HTTPError as e: assert e.code == 404
    finally:
        p.terminate(); p.wait()
    print("ĐẠT: cả hai cách chạy đều ổn")


with tempfile.TemporaryDirectory() as tam:
    asyncio.run(chay(tam))
