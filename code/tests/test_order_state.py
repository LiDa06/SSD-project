from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from time import monotonic, sleep

import pytest
from app.models import Order, User
from app.order_state import accept, cancel, complete
from sqlalchemy import select, text
from sqlalchemy.orm import Session


@pytest.fixture
def order_ids(engine):
    with Session(engine) as db, db.begin():
        owner = User(login="state-customer", password_hash="unused", role="Customer")
        worker = User(login="state-employee", password_hash="unused", role="Employee")
        db.add_all([owner, worker])
        db.flush()
        order = Order(owner_id=owner.id, total_price=130)
        db.add(order)
        db.flush()
        return order.id, owner.id, worker.id


def state(db, order_id):
    return db.execute(
        select(Order.status, Order.employee_id).where(Order.id == order_id)
    ).one()


def test_stale_command_does_not_overwrite_assignment(engine, order_ids):
    order_id, owner, employee = order_ids
    with Session(engine) as db:
        assert state(db, order_id) == ("Created", None)
    with Session(engine) as db, db.begin():
        assert state(db, order_id) == ("Created", None)
        assert accept(db, order_id, employee)
    with Session(engine) as db, db.begin():
        assert not cancel(db, order_id, owner)
    with Session(engine) as db:
        assert state(db, order_id) == ("Processing", employee)


def test_terminal_order_cannot_be_reopened(engine, order_ids):
    order_id, owner, employee = order_ids
    with Session(engine) as db, db.begin():
        assert cancel(db, order_id, owner)
        assert not accept(db, order_id, employee)
        assert not complete(db, order_id, employee)
    with Session(engine) as db:
        assert state(db, order_id) == ("Cancelled", None)


@pytest.mark.postgres
@pytest.mark.parametrize("first_operation", ["accept", "cancel"])
def test_overlapping_postgres_updates_recheck_current_state(engine, order_ids, first_operation):
    if engine.dialect.name != "postgresql":
        pytest.skip("Set TEST_DATABASE_URL to run with PostgreSQL")

    order_id, owner, employee = order_ids
    worker_pid = Queue()

    def run_second_transaction():
        with Session(engine) as db, db.begin():
            db.execute(text("SET LOCAL lock_timeout = '10s'"))
            assert state(db, order_id) == ("Created", None)
            worker_pid.put(db.scalar(text("SELECT pg_backend_pid()")))
            if first_operation == "accept":
                return cancel(db, order_id, owner)
            return accept(db, order_id, employee)

    with ThreadPoolExecutor(max_workers=1) as pool, Session(engine) as first:
        with first.begin():
            assert state(first, order_id) == ("Created", None)
            if first_operation == "accept":
                assert accept(first, order_id, employee)
            else:
                assert cancel(first, order_id, owner)
            later = pool.submit(run_second_transaction)
            pid = worker_pid.get(timeout=5)
            deadline = monotonic() + 5
            blocking = text("SELECT pg_backend_pid() = ANY(pg_blocking_pids(:pid))")
            while not first.scalar(blocking, {"pid": pid}):
                assert monotonic() < deadline, "Expected overlap on the same row"
                sleep(0.01)
        assert later.result(timeout=5) is False
    with Session(engine) as db:
        expected = ("Processing", employee) if first_operation == "accept" else ("Cancelled", None)
        assert state(db, order_id) == expected
