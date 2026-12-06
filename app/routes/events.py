from flask import Blueprint

bp = Blueprint("events", __name__)


@bp.route("/")
def index():
    # TODO (Eda): etkinlik listesi, arama ve filtre
    return "Evently calisiyor"
