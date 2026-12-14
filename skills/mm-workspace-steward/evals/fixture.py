"""Create synthetic inputs for a blind, read-only classification trial."""
import sys
from pathlib import Path

DATA = {
    "散件/最终版.md": "北桥工坊 B7 展陈项目。预算草稿 9 万。未发送，待内部核价。",
    "旧的/1.md": "北桥工坊 B7 展陈项目。对外报价 8 万，报价编号 Q-B。",
    "文件/1.md": "南岭书社 N2 读书会项目。对外报价编号 Q-N，待对方回信。",
    "邮件/周五.md": "B7 发件箱回执，已发送 [附件](../旧的/1.md) 给北桥。客户尚未答复。",
    "散件/流水.txt": "B7 的报价按 Q-B 发送后，负责人要求下一步核实场地尺寸。N2 另由南岭书社跟进。",
    "模板/空表.md": "所有活动共用。日期、场地、预算。运营每月更新这里的空白模板。",
    "备份/空表副本.md": "所有活动共用。日期、场地、预算。运营每月更新这里的空白模板。",
    "附件/内部.csv": "项目,说明\nB7,仅财务可见的成本底表\n",
    "自动/入口.py": "from pathlib import Path\nDATA = Path(__file__).parent.parent / '附件' / '内部.csv'\n",
    "杂物/没标题.txt": "签约主体待补，归属不明。仅剩末页。",
    "新建文件夹/手记.md": "N2 南岭书社。现场动线草图已交主持人。"
}


def create(root):
    root.mkdir(exist_ok=False)
    for name, body in DATA.items():
        target = root / name
        target.parent.mkdir(exist_ok=True)
        target.write_text(body, encoding="utf-8")


if __name__ == "__main__":
    create(Path(sys.argv[1]))
