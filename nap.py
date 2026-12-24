"""python nap.py file.csv          nạp hoặc cập nhật từ vào kho
python nap.py --xuat file.csv   xuất toàn bộ kho ra CSV để sửa bằng Excel"""
import sys

import kho

match sys.argv[1:]:
    case ["--xuat", f]:
        print(f"Đã xuất {kho.xuat_csv(f)} từ ra {f}")
    case [f] if not f.startswith("-"):
        print(f"Đã nạp {kho.nap_csv(f)} từ. Kho hiện có {len(kho.tat_ca())} từ.")
    case _:
        sys.exit(__doc__)
