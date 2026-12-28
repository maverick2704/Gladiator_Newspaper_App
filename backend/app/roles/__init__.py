"""Role report entry points for the existing /newspaper/me endpoint."""
from . import cxo, product_manager, devops, scrum_master, agile_team

REPORTS = {
    "cxo": cxo.populate,
    "product_manager": product_manager.populate,
    "devops": devops.populate,
    "scrum_master": scrum_master.populate,
    "agile_team": agile_team.populate,
}
