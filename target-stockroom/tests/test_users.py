from datetime import timedelta

from sqlalchemy import select

from app.extensions import db
from app.models import AuditLog, Role, User, utcnow
from tests.conftest import PASSWORD, PASSWORD_HASH, get_user


def add_admin(app, username="second"):
    with app.app_context():
        user = User(
            username=username,
            full_name="Second Admin",
            role=Role.ADMIN,
            password_hash=PASSWORD_HASH,
        )
        db.session.add(user)
        db.session.commit()
        return user.id


def test_admin_creates_user_with_temporary_password(as_admin, app):
    response = as_admin.post(
        "/admin/users/new",
        data={
            "username": "Priya",
            "full_name": "Priya Sharma",
            "email": "",
            "role": "staff",
            "password": "Welcome2026",
        },
    )
    assert response.status_code == 302
    with app.app_context():
        user = get_user("priya")
        assert user.must_change_password
        assert user.role == Role.STAFF
        entry = db.session.scalar(select(AuditLog).where(AuditLog.action == "user.created"))
        assert (entry.target, entry.username) == ("priya", "admin")


def test_duplicate_username_is_rejected(as_admin):
    response = as_admin.post(
        "/admin/users/new",
        data={
            "username": "staff",
            "full_name": "Another",
            "role": "staff",
            "password": "Welcome2026",
        },
    )
    assert b"That username is taken." in response.data


def test_role_change_is_audited(as_admin, app):
    as_admin.post(
        "/admin/users/3/edit", data={"full_name": "Staff User", "email": "", "role": "manager"}
    )
    with app.app_context():
        assert get_user("staff").role == Role.MANAGER
        entry = db.session.scalar(select(AuditLog).where(AuditLog.action == "user.updated"))
        assert entry.details == {"role": ["staff", "manager"]}


def test_admin_cannot_deactivate_themselves(as_admin, app):
    response = as_admin.post("/admin/users/1/toggle-active", follow_redirects=True)
    assert b"can&#39;t deactivate your own account" in response.data
    with app.app_context():
        assert get_user("admin").is_active


def test_last_admin_cannot_step_down(as_admin, app):
    response = as_admin.post(
        "/admin/users/1/edit", data={"full_name": "Admin User", "email": "", "role": "manager"}
    )
    assert b"only active admin" in response.data
    with app.app_context():
        assert get_user("admin").role == Role.ADMIN


def test_admin_can_step_down_when_another_admin_exists(as_admin, app):
    add_admin(app)
    response = as_admin.post(
        "/admin/users/1/edit", data={"full_name": "Admin User", "email": "", "role": "manager"}
    )
    assert response.headers["Location"] == "/"
    with app.app_context():
        assert get_user("admin").role == Role.MANAGER
    assert as_admin.get("/admin/users").status_code == 403


def test_inactive_admins_do_not_count_towards_the_minimum(as_admin, app):
    second_id = add_admin(app)
    as_admin.post(f"/admin/users/{second_id}/toggle-active")
    response = as_admin.post(
        "/admin/users/1/edit", data={"full_name": "Admin User", "email": "", "role": "staff"}
    )
    assert b"only active admin" in response.data


def test_admin_can_deactivate_and_reactivate_others(as_admin, app):
    as_admin.post("/admin/users/3/toggle-active")
    with app.app_context():
        assert not get_user("staff").is_active
    as_admin.post("/admin/users/3/toggle-active")
    with app.app_context():
        assert get_user("staff").is_active


def test_reset_password_clears_lockout_and_forces_change(as_admin, app):
    with app.app_context():
        staff = get_user("staff")
        staff.locked_until = utcnow() + timedelta(minutes=10)
        staff.failed_logins = 3
        db.session.commit()

    response = as_admin.post("/admin/users/3/reset-password", data={"password": "Fresh2026x"})
    assert response.status_code == 302
    with app.app_context():
        staff = get_user("staff")
        assert staff.check_password("Fresh2026x")
        assert staff.must_change_password
        assert not staff.is_locked
        assert staff.failed_logins == 0


def test_reset_password_enforces_strength(as_admin, app):
    response = as_admin.post(
        "/admin/users/3/reset-password", data={"password": "weak"}, follow_redirects=True
    )
    assert b"Password not changed" in response.data
    with app.app_context():
        assert get_user("staff").check_password(PASSWORD)
