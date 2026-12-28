# Role module layout

The project keeps one shared data layer and one authenticated newspaper endpoint. Each role has its own frontend page and backend report assembly module. This structure follows the five workstreams in the project plan. File organization does not claim who authored the code or reconstruct Git history.

| Workstream | Frontend page | Backend report module |
| --- | --- | --- |
| CXO | `frontend/src/pages/cxo/Page.jsx` | `backend/app/roles/cxo.py` |
| Product Manager | `frontend/src/pages/product_manager/Page.jsx` | `backend/app/roles/product_manager.py` |
| DevOps | `frontend/src/pages/devops/Page.jsx` | `backend/app/roles/devops.py` |
| Scrum Master | `frontend/src/pages/scrum_master/Page.jsx` | `backend/app/roles/scrum_master.py` |
| Agile Team | `frontend/src/pages/agile_team/Page.jsx` | `backend/app/roles/agile_team.py` |

The frontend pages own role labels and reader guide text. The shared `Newspaper.jsx`, `FrontPage.jsx`, `ReaderTools.jsx`, and `RoleDesk.jsx` components continue to render the newspaper and its controls. Routes in `main.jsx` select the corresponding page and enforce the existing role guard.

The backend modules own the order and selection of metrics for each role. `backend/app/services/sections.py` contains calculations shared across roles. `backend/app/services/newspaper.py` loads the authorized views and dispatches to the role module. `backend/app/router.py` keeps the existing `/newspaper/me` route, which chooses the role from the authenticated user. Authentication, team resolution, source lookup, export, and the SQLite reporting views remain shared.

The five workstreams can follow the original schedule. Day 1 is the shared data layer. Day 2 is each role's backend report module. Day 3 is each role's frontend page. Day 4 is integration through the common route and newspaper components. Day 5 is role testing and demonstration.

Run `npm --prefix frontend run build` and `.venv/bin/python -m pytest -q tests` from the repository root after changing a role module. Run `.venv/bin/python -m pytest -qs tests/browser_check.py` with Chrome and Node 26 to verify all five pages in a browser.
