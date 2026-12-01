import threading
import traceback
import O4_UI_Utils as UI

# Protects the shared success flag and progress counters updated by workers.
_lock = threading.Lock()

################################################################################
class parallel_worker(threading.Thread):
    def __init__(self, task, queue, progress=None, success=None):
        threading.Thread.__init__(self)
        self._task = task
        self._queue = queue
        self._progress = progress
        self._success = success if success is not None else [1]

    def run(self):
        while True:
            args = self._queue.get()
            if isinstance(args, str) and args == "quit":
                try:
                    UI.progress_bar(self._progress["bar"], 100)
                except Exception:
                    pass
                return 1
            try:
                result = self._task(*args)
            except Exception:
                # A failing task must not silently kill the worker (which
                # would leave the rest of the queue unprocessed) nor be
                # counted as a success.
                UI.vprint(
                    0,
                    "ERROR in",
                    getattr(self._task, "__name__", "task"),
                    "with arguments",
                    args,
                )
                UI.vprint(1, traceback.format_exc())
                result = 0
            with _lock:
                if not result:
                    self._success[0] = 0
                if self._progress:
                    self._progress["done"] += 1
                    done = self._progress["done"]
            if self._progress:
                UI.progress_bar(
                    self._progress["bar"],
                    int(100 * done / (done + self._queue.qsize())),
                )
            if UI.red_flag:
                return 0

################################################################################
def parallel_execute(task, queue, nbr_workers, progress=None):
    workers = []
    success = [1]
    for _ in range(nbr_workers):
        queue.put("quit")
        worker = parallel_worker(task, queue, progress, success)
        worker.start()
        workers.append(worker)
    for worker in workers:
        worker.join()
    if UI.red_flag:
        return 0
    return success[0]


################################################################################
def parallel_launch(task, queue, nbr_workers, progress=None):
    workers = []
    for _ in range(nbr_workers):
        worker = parallel_worker(task, queue, progress)
        worker.start()
        workers.append(worker)
    return workers

################################################################################
def parallel_join(workers):
    for worker in workers:
        worker.join()