"""文章里展示的几段代码，一字不差地放在这里：toy.py 用虚拟时钟执行它们，serve_check.py 起一个真的 HTTP 服务执行它们。"""

CODE_SERVER = '''import threading

tasks = {}                                    # 编号 → 这个任务现在的样子

def start(command):                           # 有人来开任务
    tid = f"t_{len(tasks) + 1}"
    tasks[tid] = {"id": tid, "status": "working"}
    threading.Thread(target=work, args=(tid, command)).start()    # ①
    return tasks[tid]                         # ②

def work(tid, command):                       # 在后台慢慢跑
    result = run_tests(command)               # ③
    tasks[tid] = {"id": tid, "status": "completed", "result": result}

def get(tid):                                 # 有人拿着编号来问
    return tasks[tid]                         # ④
'''

CODE_POLL = '''import time

DONE = ("completed", "failed", "cancelled")

def wait_for(tid, gap):
    while True:
        time.sleep(gap)                       # 先歇 gap 这么久
        task = http_get(f"/tasks/{tid}")      # 问一次
        if task["status"] in DONE:
            return task
'''

CODE_TOOL = '''def run_tool(name, args):
    if name == "run_tests":
        task = http_post("/tasks", args)      # 拿到编号
        task = wait_for(task["id"], 10)       # 等和问都在这里
        return json.dumps(task, ensure_ascii=False)
'''

CODE_HOOK = '''handled = set()                               # 已经交给模型的任务编号
inbox = []                                    # 等着交给模型的结果

def deliver(tid):                             # 不管从哪条路得知，都走这里
    task = http_get(f"/tasks/{tid}")          # 拿编号去取结果
    if task["status"] in DONE and tid not in handled:
        handled.add(tid)                      # 先记下来，再交
        inbox.append(task)

def on_webhook(headers, body):                # 对方发来通知
    tid = body["data"]["id"]
    threading.Thread(target=deliver, args=(tid,)).start()    # 另开一条线去取
    return 200                                # 马上回「收到」
'''

CODE_CANCEL = '''def work(tid, files):                         # 25 个测试文件，一个 5 s
    for i, file in enumerate(files):
        if tasks[tid].get("cancel"):          # 每跑一个之前，看一眼旗子
            tasks[tid] = {"id": tid, "status": "cancelled",
                          "message": f"跑完了 {i}/{len(files)} 个文件"}
            return
        run_file(file)
    tasks[tid] = {"id": tid, "status": "completed"}

def cancel(tid):                              # 有人要取消
    tasks[tid]["cancel"] = True               # 只是插一面旗子
'''
