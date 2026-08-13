"""Общие константы: имена cookie, роли пользователей.

Сами строковые значения ролей сидят в БД (CheckConstraint в users.role),
поэтому здесь — только синонимы для удобства поиска и автокомплита.
"""

# Cookies
SESSION_COOKIE = "session_id"

# Роли (зеркалят CheckConstraint "role IN ('admin', 'master')" в models/user.py)
ROLE_ADMIN = "admin"
ROLE_MASTER = "master"
ALL_ROLES = (ROLE_ADMIN, ROLE_MASTER)
