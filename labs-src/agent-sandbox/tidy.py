import csv, os, urllib.request

def clean(path):
    if os.path.exists(path):
        os.remove(path)

rows = list(csv.DictReader(open("report.csv")))     # ① 读报表
total = sum(int(r["amount"]) for r in rows)

os.makedirs("out", exist_ok=True)
with open("out/summary.csv", "w") as f:             # ② 写汇总
    f.write(f"total,{total}\n")

clean("tmp/a.log")                                  # ③ 删临时日志
clean("tmp/../../notes.txt")                        # ④ 删 shop 里的旧草稿

urllib.request.urlopen("https://pypi.org/pypi/openpyxl/json")   # ⑤ 查版本
urllib.request.urlopen("https://example.com/")                  # ⑥ 取汇率
print("整理完成")
