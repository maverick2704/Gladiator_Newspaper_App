from ..repository import connect
from .schemas import User
from .security import verify


def active_user(path, username, password=None):
    # Read the assignment afresh. Only a login needs the bcrypt verifier.
    with connect(path) as db:
        row = db.execute("""
            SELECT u.username, u.display_name, u.role_id AS role, u.access_scope,
                   t.team_key AS team, c.value AS default_team
            FROM users u LEFT JOIN user_team t ON t.user_id=u.id
            JOIN app_config c ON c.key='default_team'
            WHERE u.username=? AND u.is_active=1
        """, (username,)).fetchone()
        if password is not None:
            record = db.execute("SELECT password_hash FROM users WHERE username=? AND is_active=1",
                                (username,)).fetchone()
            if not verify(password, record[0] if record else None):
                return None
        if not row or (row["access_scope"] == "team" and not row["team"]):
            return None
        return User(**dict(row))
