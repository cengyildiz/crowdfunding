"""Extra sample projects should load in both fresh and existing DBs."""
from ekle_6_proje import PROJECTS
from database import connect, init_db


def test_six_extra_projects_exist_and_seed_is_idempotent(client):
    titles = {project[0] for project in PROJECTS}
    assert len(titles) == 6

    def snapshot():
        conn = connect()
        try:
            present = {row["title"] for row in conn.execute("SELECT title FROM projects")}
            count = conn.execute("SELECT COUNT(*) FROM donations").fetchone()[0]
            return present, count
        finally:
            conn.close()

    first_titles, first_donations = snapshot()
    assert titles <= first_titles
    init_db()  # Called again when an app worker starts: must not duplicate.
    second_titles, second_donations = snapshot()
    assert first_titles == second_titles
    assert first_donations == second_donations
