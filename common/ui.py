"""Bootstrap, the brand stylesheet and the base page, served by both apps."""

from flask import Blueprint

bp = Blueprint(
    "common",
    __name__,
    static_folder="static",
    static_url_path="/common",
    template_folder="templates",
)
