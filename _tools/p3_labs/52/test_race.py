import threading

from store import Store


def test_two_servers_never_hand_out_more_copies_than_exist(tmp_path):
    path = str(tmp_path / "test.db")
    Store(path).reset_demo()
    servers = [Store(path), Store(path)]  # like two server processes: nothing shared but the file
    start_together = threading.Barrier(10)

    def press_borrow(i):
        start_together.wait()
        servers[i % 2].borrow(1, f"member{i}")

    threads = [threading.Thread(target=press_borrow, args=(i,)) for i in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    book = Store(path).get_book(1)
    assert (book["loans"], book["available"]) == (3, 0)


def test_unknown_book_and_empty_shelf(tmp_path):
    store = Store(str(tmp_path / "test.db"))
    store.reset_demo()
    assert store.borrow(99, "sam") == {"result": "no_such_book"}
    for member in ["a", "b"]:
        store.borrow(4, member)  # the magazine has 1 copy (policies aside, the store just counts)
    assert store.borrow(4, "c") == {"result": "none_left"}
