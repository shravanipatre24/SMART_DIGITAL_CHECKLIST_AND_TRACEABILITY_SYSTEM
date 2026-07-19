import json
import logging
import os
import re
from functools import wraps
from typing import Optional

from flask import Flask, jsonify, render_template, request, session, redirect, url_for, current_app
from flask_cors import CORS
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField
from wtforms.validators import DataRequired, Length
from flask_bcrypt import Bcrypt

# Import configuration
from config import get_config

# Import database models
from models import db

# Import services
from services import (
    create_user_service,
    create_checklist_service,
    create_submission_service
)

# Import processor for Excel processing
try:
    import processor as processor_module
except ImportError:
    processor_module = None

# Import maintenance AI blueprint
try:
    from maintenance_ai import maintenance_bp
except ImportError:
    maintenance_bp = None

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ============ WORKBOOK MAP ============
# Merged from both app.py versions — covers all known slugs

WORKBOOK_MAP = {
    "fms": "FMS.xlsx",
    "fms_checklist": "FMS.xlsx",
    "7_fms": "7. FMS.xlsx",
    "fan_motor_assembly_balancing": "FanMotorAB.xlsx",
    "5_fan_motor_assembly": "5. FAN MOTOR ASSEMBLY.xlsx",
    "leak_testing": "LeakTesting.xlsx",
    "2_dlt": "2. DLT.xlsx",
    "module_assembly_testing": "ModuleAssembly.xlsx",
    "3_module_assly": "3. MODULE ASSLY.xlsx",
    "wheel_crimping": "Wheel crimping.xlsx",
    "1_ep6_crimping_startup": "1. EP6 CRIMPING STARTUP.xlsx",
    "1b_clinching": "1b CLINCHING.xlsx",
    "4_ep6_final_testing_startup": "4. EP6 FINAL TESTING STARTUP.xlsx",
    "6_balancing": "6. BALANCING.xlsx",
    "8_ep6_firewall_startup": "8. EP6 FIREWALL STARTUP.xlsx",
}


def _migrate_submission_columns():
    """Add new columns to submissions table if they don't exist (SQLite safe)."""
    try:
        from sqlalchemy import text
        with db.engine.connect() as conn:
            existing = [row[1] for row in conn.execute(text("PRAGMA table_info(submissions)"))]
            for col, definition in [
                ("rejection_reason", "TEXT"),
                ("reviewed_by",      "VARCHAR(100)"),
                ("reviewed_at",      "DATETIME"),
            ]:
                if col not in existing:
                    conn.execute(text(f"ALTER TABLE submissions ADD COLUMN {col} {definition}"))
                    conn.commit()
                    logger.info(f"Added column: submissions.{col}")
    except Exception as e:
        logger.warning(f"Migration warning: {e}")


def _seed_demo_users(bcrypt):
    """Create demo users if they don't already exist."""
    from models import User

    demo_users = [
        {
            "name": "Demo Admin",
            "employee_id": "ADM001",
            "machine_id": "MACH001",
            "password": "pass123",
            "role": "Admin",
            "assigned_checklists": "[]"
        },
        {
            "name": "Demo Supervisor",
            "employee_id": "SUP001",
            "machine_id": "MACH001",
            "password": "pass123",
            "role": "Supervisor",
            "assigned_checklists": "[]"
        },
        {
            "name": "Demo Operator",
            "employee_id": "OP001",
            "machine_id": "MACH001",
            "password": "pass123",
            "role": "Operator",
            "assigned_checklists": json.dumps([
                "1_ep6_crimping_startup", "1b_clinching", "2_dlt",
                "3_module_assly", "4_ep6_final_testing_startup",
                "5_fan_motor_assembly", "6_balancing", "7_fms",
                "8_ep6_firewall_startup", "fan_motor_assembly_balancing",
                "fms", "leak_testing", "module_assembly_testing", "wheel_crimping"
            ])
        },
    ]

    for u in demo_users:
        if not User.query.filter_by(employee_id=u["employee_id"]).first():
            user = User(
                name=u["name"],
                employee_id=u["employee_id"],
                machine_id=u["machine_id"],
                password_hash=bcrypt.generate_password_hash(u["password"]).decode("utf-8"),
                role=u["role"],
                assigned_checklists=u["assigned_checklists"]
            )
            db.session.add(user)
            logger.info(f"Seeded demo user: {u['employee_id']} ({u['role']})")

    db.session.commit()


def create_app(config_name=None):
    """Application factory pattern."""
    app = Flask(__name__)

    # Load configuration
    config_class = get_config(config_name)
    app.config.from_object(config_class)

    # Inject merged WORKBOOK_MAP into config so routes can access it
    app.config["WORKBOOK_MAP"] = WORKBOOK_MAP

    # Initialize extensions
    CORS(app, supports_credentials=True, origins=app.config.get("CORS_ORIGINS", ["http://127.0.0.1:5000"]))
    bcrypt = Bcrypt(app)

    # Initialize database
    db.init_app(app)

    # Create tables if they don't exist
    with app.app_context():
        from models import User, Submission
        db.create_all()
        _migrate_submission_columns()
        _seed_demo_users(bcrypt)

    # Initialize services
    app.user_service = create_user_service(app.config["USERS_FILE"])
    app.checklist_service = create_checklist_service(
        app.config["SCHEMA_DIR"],
        app.config["TEMPLATE_DIR"]
    )
    app.submission_service = create_submission_service(
        app.config["SUBMISSION_DIR"],
        app.config["ACTIVE_DIR"],
        processor_module
    )

    # Register routes
    register_routes(app, bcrypt)

    # Register maintenance AI blueprint
    if maintenance_bp is not None:
        app.register_blueprint(maintenance_bp)

    # Inject cache-busting version into all templates
    import time as _time
    _static_version = str(int(_time.time()))

    @app.context_processor
    def inject_cache_bust():
        return {"cache_bust": _static_version}

    # Disable static file caching
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    # Error handlers
    register_error_handlers(app)

    return app


def _cleanup_rejected_submission(submission, config):
    """
    Before a resubmission: delete the old rejected JSON file and reset
    the Excel active file so the rejected data is gone from the sheet.
    """
    from pathlib import Path
    import shutil

    submission_dir = Path(config.get("SUBMISSION_DIR", "data/submissions"))
    active_dir     = Path(config.get("ACTIVE_DIR",     "data/active"))
    checklist_dir  = Path(config.get("SCHEMA_DIR",     "data/checklists"))
    # 1. Delete the old JSON file on disk
    pattern = f"{submission.batch_no}_({submission.checklist_no})_{submission.slug}_*.json"
    for match in submission_dir.rglob(pattern):
        try:
            match.unlink()
            logger.info(f"Deleted rejected submission file: {match.name}")
        except Exception as e:
            logger.warning(f"Could not delete rejected file {match}: {e}")

    # 2. Reset the Excel active file — copy a fresh template so the
    #    rejected operator's data is no longer in the sheet.
    workbook_map = {
        "fms": "FMS.xlsx", "fms_checklist": "FMS.xlsx", "7_fms": "7. FMS.xlsx",
        "fan_motor_assembly_balancing": "FanMotorAB.xlsx",
        "5_fan_motor_assembly": "5. FAN MOTOR ASSEMBLY.xlsx",
        "leak_testing": "LeakTesting.xlsx", "2_dlt": "2. DLT.xlsx",
        "module_assembly_testing": "ModuleAssembly.xlsx",
        "3_module_assly": "3. MODULE ASSLY.xlsx",
        "wheel_crimping": "Wheel crimping.xlsx",
        "1_ep6_crimping_startup": "1. EP6 CRIMPING STARTUP.xlsx",
        "1b_clinching": "1b CLINCHING.xlsx",
        "4_ep6_final_testing_startup": "4. EP6 FINAL TESTING STARTUP.xlsx",
        "6_balancing": "6. BALANCING.xlsx",
        "8_ep6_firewall_startup": "8. EP6 FIREWALL STARTUP.xlsx",
    }
    template_name = workbook_map.get(submission.slug)
    if template_name:
        active_file   = active_dir   / f"{submission.batch_no}_{template_name}"
        template_file = checklist_dir / template_name
        if active_file.exists() and template_file.exists():
            try:
                shutil.copy(template_file, active_file)
                logger.info(f"Reset active Excel for resubmission: {active_file.name}")
            except Exception as e:
                logger.warning(f"Could not reset Excel file: {e}")


def _update_submission_file_status(submission, action, reviewer, reason, reviewed_at=None):
    """Update verify_status and audit fields in the submission JSON file on disk."""
    from pathlib import Path
    from config import get_config
    from datetime import datetime, timezone
    config = get_config()
    submission_dir = Path(config.SUBMISSION_DIR)

    pattern = f"{submission.batch_no}_({submission.checklist_no})_{submission.slug}_*.json"
    matches = list(submission_dir.rglob(pattern))
    if not matches:
        return

    # Use the provided server timestamp, or fall back to now
    if reviewed_at is None:
        reviewed_at = datetime.now()
    approved_at_str = reviewed_at.strftime("%Y-%m-%dT%H:%M:%S")

    filepath = matches[0]
    data = json.loads(filepath.read_text(encoding="utf-8"))

    # ── summary block (Excel-compatible field IDs) ──
    if "summary" not in data:
        data["summary"] = {}
    data["summary"]["verify_status"] = "Approved" if action == "approve" else "Rejected"
    data["summary"]["reviewed_by"]   = reviewer
    if action == "reject":
        data["summary"]["rejection_reason"] = reason
    if action == "approve":
        data["summary"]["set_up_approved_by_cc"] = reviewer
        data["summary"]["set_up_approved_time"]  = approved_at_str

    # ── audit block (structured, server-only) ──
    if "audit" not in data:
        data["audit"] = {}
    data["audit"]["approval_status"] = "Approved" if action == "approve" else "Rejected"
    data["audit"]["approved_by"]     = reviewer if action == "approve" else None
    data["audit"]["approved_at"]     = approved_at_str if action == "approve" else None
    if action == "reject":
        data["audit"]["rejection_reason"] = reason

    filepath.write_text(json.dumps(data, indent=2), encoding="utf-8")


def register_routes(app, bcrypt):
    """Register all routes."""

    # ============ DATABASE AUTH ============

    def db_authenticate(employee_id: str, password: str, machine_id: str = None) -> Optional[dict]:
        """Authenticate user from MySQL database."""
        from models import User

        try:
            user = User.query.filter_by(employee_id=employee_id).first()
            if not user:
                return None

            # Check machine_id if provided
            if machine_id and user.machine_id != machine_id:
                return None

            # Verify password
            if bcrypt.check_password_hash(user.password_hash, password):
                return {
                    "name": user.name,
                    "employee_id": user.employee_id,
                    "machine_id": user.machine_id,
                    "role": user.role,
                    "assigned_checklists": json.loads(user.assigned_checklists) if user.assigned_checklists else []
                }
            return None
        except Exception as e:
            logger.error(f"Database authentication error: {e}")
            return None

    # ============ AUTH DECORATORS ============

    def login_required(f):
        """Decorator to protect routes that require authentication."""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "user" not in session:
                # Return JSON 401 for API routes, redirect for page routes
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required"}), 401
                return redirect(url_for("login_page"))
            return f(*args, **kwargs)
        return decorated_function

    def role_required(*allowed_roles):
        """Decorator to protect routes that require specific roles."""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if "user" not in session:
                    if request.path.startswith("/api/"):
                        return jsonify({"error": "Authentication required"}), 401
                    return redirect(url_for("login_page"))
                user_role = session["user"].get("role")
                if user_role not in allowed_roles:
                    return jsonify({"error": "Access denied"}), 403
                return f(*args, **kwargs)
            return decorated_function
        return decorator

    def build_user_session(user):
        """Build user session dict - DRY helper."""
        return {
            "name": user.get("name"),
            "employee_id": user.get("employee_id"),
            "role": user.get("role"),
            "assigned_checklists": user.get("assigned_checklists", []),
            "machine_id": user.get("machine_id")
        }

    # ============ PAGE ROUTES ============

    @app.route("/")
    def home():
        return render_template("login.html")

    @app.route("/login", methods=["GET", "POST"])
    def login_page():
        if request.method == "POST":
            data = request.form
            employee_id = data.get("employee_id", "").strip()
            machine_id = data.get("machine-id", "").strip()
            password = data.get("password", "")

            user = db_authenticate(employee_id, password, machine_id if machine_id else None)
            if user:
                session["user"] = build_user_session(user)
                role = user.get("role")
                if role == "Admin":
                    return redirect(url_for("admin_page"))
                elif role == "Supervisor":
                    return redirect(url_for("supervisor_page"))
                else:
                    return redirect(url_for("operator_page"))
            else:
                return render_template("login.html", error="Invalid credentials")

        return render_template("login.html")

    @app.route("/api/login", methods=["POST"])
    def api_login():
        """API endpoint for login."""
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Invalid request"}), 400

        employee_id = data.get("employee_id", "").strip()
        machine_id = data.get("machine_id", "").strip()
        password = data.get("password", "")

        if not employee_id or not password:
            return jsonify({"error": "Employee ID and password are required"}), 400

        # Machine ID is optional for backward compatibility
        user = db_authenticate(employee_id, password, machine_id if machine_id else None)
        if not user:
            return jsonify({"error": "Invalid Employee ID, Machine ID, or password"}), 401

        session["user"] = build_user_session(user)

        return jsonify({
            "message": "Login successful",
            "name": user.get("name"),
            "employee_id": user.get("employee_id"),
            "machine_id": user.get("machine_id"),
            "role": user.get("role"),
            "assigned_checklists": user.get("assigned_checklists", [])
        })

    @app.route("/logout")
    def logout():
        """Logout route - clears session."""
        session.clear()
        return redirect(url_for("login_page"))

    @app.route("/api/logout", methods=["POST"])
    def api_logout():
        """API logout - clears session, returns JSON."""
        session.clear()
        return jsonify({"message": "Logged out"})

    @app.route("/register", methods=["GET", "POST"])
    def register_page():
        from models import User

        if request.method == "POST":
            data = request.form
            name = data.get("name", "").strip()
            employee_id = data.get("employee_id", "").strip()
            machine_id = data.get("machine_id", "").strip()
            password = data.get("password", "")
            role = data.get("role", "Operator")
            assigned = data.getlist("assigned_checklists")

            if not name or not employee_id or not machine_id or not password:
                return render_template("register.html", error="All fields required")

            existing = User.query.filter_by(employee_id=employee_id).first()
            if existing:
                return render_template("register.html", error="Employee ID already exists")

            password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
            new_user = User(
                name=name,
                employee_id=employee_id,
                machine_id=machine_id,
                password_hash=password_hash,
                role=role,
                assigned_checklists=json.dumps(assigned)
            )

            try:
                db.session.add(new_user)
                db.session.commit()
                return render_template("register.html", success="Registered successfully!")
            except Exception as e:
                logger.error(f"Registration error: {e}")
                return render_template("register.html", error="Registration failed")

        return render_template("register.html")

    @app.route("/api/register", methods=["POST"])
    def api_register():
        """API endpoint for registration."""
        from models import User

        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Invalid request"}), 400

        name = data.get("name", "").strip()
        employee_id = data.get("employee_id", "").strip()
        machine_id = data.get("machine_id", "").strip()
        password = data.get("password", "")
        role = data.get("role", "Operator")
        assigned_checklists = data.get("assigned_checklists", [])

        if not name or not employee_id or not machine_id or not password:
            return jsonify({"error": "Name, Employee ID, Machine ID, and password are required"}), 400

        existing = User.query.filter_by(employee_id=employee_id).first()
        if existing:
            return jsonify({"error": "Employee ID already exists"}), 400

        password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
        new_user = User(
            name=name,
            employee_id=employee_id,
            machine_id=machine_id,
            password_hash=password_hash,
            role=role,
            assigned_checklists=json.dumps(assigned_checklists)
        )

        try:
            db.session.add(new_user)
            db.session.commit()
            return jsonify({
                "message": "Registration successful",
                "employee_id": employee_id
            })
        except Exception as e:
            logger.error(f"Registration error: {e}")
            return jsonify({"error": "Registration failed"}), 500

    @app.route("/admin")
    @login_required
    @role_required("Admin")
    def admin_page():
        return render_template("admin.html")

    @app.route("/supervisor")
    @login_required
    @role_required("Admin", "Supervisor")
    def supervisor_page():
        from models import Submission
        submissions = Submission.query.order_by(Submission.created_at.desc()).all()
        initial_data = []
        for s in submissions:
            initial_data.append({
                "id": s.id,
                "slug": s.slug,
                "category": s.category,
                "batch": s.batch_no,
                "sequence": s.checklist_no,
                "operator": s.operator_name,
                "operator_id": s.operator_id,
                "machine_id": s.machine_id,
                "shift": s.shift,
                "date": s.created_at.strftime("%Y-%m-%d") if s.created_at else "",
                "time": s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else "",
                "submitted_at": s.created_at.isoformat() if s.created_at else "",
                "status": s.verify_status,
                "rejection_reason": s.rejection_reason or "",
                "reviewed_by": s.reviewed_by or "",
                "approved_by": s.reviewed_by if s.verify_status == "Approved" else None,
                "approved_at": s.reviewed_at.isoformat() if s.reviewed_at and s.verify_status == "Approved" else None,
            })
        return render_template("supervisor.html", initial_submissions=json.dumps(initial_data))

    @app.route("/operator")
    @login_required
    def operator_page():
        from flask import make_response
        resp = make_response(render_template("operator.html"))
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        resp.headers["Pragma"] = "no-cache"
        return resp

    @app.route("/api/checklists/<slug>/status")
    @login_required
    def checklist_status(slug: str):
        """Return submission status for today for this operator+slug (multiple submissions allowed)."""
        from models import Submission
        from datetime import date, datetime
        operator_id = session.get("user", {}).get("employee_id")
        today_str = date.today().isoformat()

        # All submissions for this operator+slug today
        today_subs = Submission.query.filter(
            Submission.operator_id == operator_id,
            Submission.slug == slug,
            Submission.created_at >= datetime.fromisoformat(today_str)
        ).order_by(Submission.created_at.desc()).all()

        submissions_today = [
            {
                "submission_id": s.id,
                "shift": s.shift or "no_shift",
                "status": s.verify_status,
                "rejection_reason": s.rejection_reason or "",
                "reviewed_by": s.reviewed_by or "",
                "batch_no": s.batch_no,
                "checklist_no": s.checklist_no,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in today_subs
        ]

        # Latest overall submission for legacy compatibility
        latest = today_subs[0] if today_subs else None
        return jsonify({
            "status": latest.verify_status if latest else "not_submitted",
            "submission_id": latest.id if latest else None,
            "rejection_reason": latest.rejection_reason or "" if latest else "",
            "reviewed_by": latest.reviewed_by or "" if latest else "",
            "batch_no": latest.batch_no if latest else None,
            "checklist_no": latest.checklist_no if latest else None,
            "submissions_today": submissions_today,
            "total_today": len(today_subs),
            # Kept for backward compatibility — always open for new submissions
            "available_shifts": ["A", "B", "C"],
        })

    @app.route("/api/checklists/<slug>/available-shifts")
    @login_required
    def available_shifts(slug: str):
        """All shifts are always available — multiple submissions are allowed."""
        ALL_SHIFTS = ["A", "B", "C"]
        return jsonify({"available_shifts": ALL_SHIFTS, "blocked_shifts": []})

    @app.route("/forms/<slug>")
    @login_required
    def form_page(slug: str):
        entry = app.checklist_service.get_checklist_by_slug(slug)
        if not entry:
            return "Checklist not found", 404

        return render_template("form.html", checklist_slug=slug, checklist=entry,
                               preselect_shift=request.args.get("shift", ""))

    @app.route("/dashboard")
    @login_required
    def supervisor_dashboard():
        return redirect(url_for("supervisor_page"))

    # ============ CHECKLIST APIs ============

    @app.route("/api/checklists")
    def api_all_checklists():
        return jsonify(app.checklist_service.get_all_checklists())

    @app.route("/api/manifest")
    def api_manifest():
        return jsonify(app.checklist_service.get_all_checklists())

    @app.route("/api/checklists/<slug>")
    def api_checklist(slug: str):
        schema = app.checklist_service.get_schema(slug)
        if schema is None:
            return jsonify({"error": "Checklist not found"}), 404
        return jsonify(schema)

    @app.route("/api/templates/<slug>")
    def api_template(slug: str):
        template = app.checklist_service.get_template(slug)
        return jsonify(template)

    @app.route("/api/checklists/<slug>/save", methods=["POST"])
    @login_required
    def save_checklist(slug: str):
        from models import Submission

        entry = app.checklist_service.get_checklist_by_slug(slug)
        if not entry:
            return jsonify({"error": "Checklist not found"}), 404

        payload = request.get_json(silent=True)

        # Validate submission
        is_valid, error_msg = app.checklist_service.validate_submission(payload)
        if not is_valid:
            return jsonify({"error": error_msg}), 400

        operator_name = session.get("user", {}).get("name", "Unknown")
        operator_id   = session.get("user", {}).get("employee_id", "Unknown")
        machine_id    = session.get("user", {}).get("machine_id", "Unknown")
        role          = session.get("user", {}).get("role", "Operator")

        # Extract shift from payload (still stored for record-keeping, no longer blocks resubmission)
        shift = payload.get("metadata", {}).get("shift", "no_shift")

        success, error, saved_data = app.submission_service.save_submission(
            slug=slug,
            category=entry.get("category", "General Checklist"),
            payload=payload,
            operator_name=operator_name,
            operator_id=operator_id,
            machine_id=machine_id
        )

        if not success:
            return jsonify({"error": f"Failed to save: {error}"}), 500

        # Save to database
        try:
            db_submission = Submission(
                slug=slug,
                category=entry.get("category", "General Checklist"),
                operator_name=operator_name,
                operator_id=operator_id,
                machine_id=machine_id,
                batch_no=saved_data.get("batch", "B001") if saved_data else "B001",
                checklist_no=saved_data.get("sequence", 1) if saved_data else 1,
                shift=shift,
                payload=json.dumps(payload),
                verify_status="Pending"
            )
            db.session.add(db_submission)
            db.session.commit()
        except Exception as e:
            logger.error(f"Database save error: {e}")

        response = {
            "message": "Checklist saved successfully.",
            "saved_file": saved_data.get("filename") if saved_data else None
        }

        if saved_data and not saved_data.get("excel_processed", True):
            response["warning"] = "Saved but Excel processing failed"

        return jsonify(response)

    # ============ SUPERVISOR APIs ============

    @app.route("/api/supervisor/pending")
    @login_required
    def get_pending_submissions():
        """Return submissions from DB with full detail for supervisor review."""
        from models import Submission
        submissions = Submission.query.order_by(Submission.created_at.desc()).all()
        result = []
        for s in submissions:
            result.append({
                "id": s.id,
                "slug": s.slug,
                "category": s.category,
                "batch": s.batch_no,
                "sequence": s.checklist_no,
                "operator": s.operator_name,
                "operator_id": s.operator_id,
                "machine_id": s.machine_id,
                "shift": s.shift,
                "date": s.created_at.strftime("%Y-%m-%d") if s.created_at else "",
                "time": s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else "",
                "submitted_at": s.created_at.isoformat() if s.created_at else "",
                "status": s.verify_status,
                "rejection_reason": s.rejection_reason or "",
                "reviewed_by": s.reviewed_by or "",
                "approved_by": s.reviewed_by if s.verify_status == "Approved" else None,
                "approved_at": s.reviewed_at.isoformat() if s.reviewed_at and s.verify_status == "Approved" else None,
            })
        return jsonify(result)

    # ============ ADMIN USER APIs ============

    @app.route("/api/health")
    def api_health():
        """Health check endpoint."""
        from datetime import datetime, timezone
        return jsonify({"status": "ok", "time": datetime.now(timezone.utc).isoformat()})

    @app.route("/api/users")
    @login_required
    @role_required("Admin")
    def get_users():
        """Get all users (Admin only)."""
        from models import User
        users = User.query.order_by(User.created_at.desc()).all()
        return jsonify([{
            "_id": u.id,
            "name": u.name,
            "employee_id": u.employee_id,
            "machine_id": u.machine_id,
            "role": u.role,
            "assigned_checklists": json.loads(u.assigned_checklists) if u.assigned_checklists else []
        } for u in users])

    @app.route("/api/users/<int:user_id>", methods=["DELETE"])
    @login_required
    @role_required("Admin")
    def delete_user(user_id):
        """Delete a user by ID (Admin only)."""
        from models import User
        user = User.query.get(user_id)
        if not user:
            return jsonify({"error": "User not found"}), 404
        # Prevent admin from deleting themselves
        if user.employee_id == session.get("user", {}).get("employee_id"):
            return jsonify({"error": "Cannot delete your own account"}), 400
        try:
            db.session.delete(user)
            db.session.commit()
            return jsonify({"message": f"User {user.name} deleted successfully"})
        except Exception as e:
            logger.error(f"Delete user error: {e}")
            return jsonify({"error": "Failed to delete user"}), 500

    @app.route("/api/submissions")
    @login_required
    def get_db_submissions():
        """Get all submissions from database."""
        from models import Submission
        submissions = Submission.query.order_by(Submission.created_at.desc()).all()
        return jsonify([s.to_dict() for s in submissions])

    @app.route("/api/my-submissions")
    @login_required
    def get_my_submissions():
        """Get submissions for the currently logged-in operator."""
        from models import Submission
        operator_id = session.get("user", {}).get("employee_id")
        submissions = Submission.query.filter_by(operator_id=operator_id)\
            .order_by(Submission.created_at.desc()).all()
        return jsonify([s.to_dict() for s in submissions])

    @app.route("/api/submissions/<int:submission_id>")
    @login_required
    @role_required("Admin", "Supervisor")
    def get_submission_detail(submission_id):
        """Get a single submission with full payload."""
        from models import Submission
        s = db.session.get(Submission, submission_id)
        if not s:
            return jsonify({"error": "Submission not found"}), 404
        data = s.to_dict()
        payload = json.loads(s.payload) if s.payload else {}
        data["payload"] = payload
        # Surface audit fields at the top level for easy consumption
        audit = payload.get("audit", {})
        data["audit"] = {
            "employee_id":     audit.get("employee_id") or s.operator_id,
            "machine_id":      audit.get("machine_id")  or s.machine_id,
            "shift":           audit.get("shift")        or s.shift,
            "submitted_at":    audit.get("submitted_at") or (s.created_at.isoformat() if s.created_at else None),
            "approval_status": audit.get("approval_status") or s.verify_status,
            "approved_by":     audit.get("approved_by")  or (s.reviewed_by if s.verify_status == "Approved" else None),
            "approved_at":     audit.get("approved_at")  or (s.reviewed_at.isoformat() if s.reviewed_at and s.verify_status == "Approved" else None),
        }
        return jsonify(data)

    @app.route("/api/supervisor/review", methods=["POST"])
    @login_required
    @role_required("Admin", "Supervisor")
    def review_submission():
        """Approve or reject a submission."""
        from models import Submission
        from datetime import datetime, timezone

        data = request.get_json(silent=True) or {}
        submission_id = data.get("submission_id")
        action = data.get("action")          # "approve" or "reject"
        reason = data.get("reason", "").strip()
        reviewer = session.get("user", {}).get("name", "Supervisor")

        if not submission_id or action not in ("approve", "reject"):
            return jsonify({"error": "submission_id and action (approve/reject) are required"}), 400

        if action == "reject" and not reason:
            return jsonify({"error": "Rejection reason is required"}), 400

        s = Submission.query.get(submission_id)
        if not s:
            return jsonify({"error": "Submission not found"}), 404

        s.verify_status = "Approved" if action == "approve" else "Rejected"
        s.reviewed_by = reviewer
        s.reviewed_at = datetime.now()
        s.rejection_reason = reason if action == "reject" else None

        # Also update the JSON file on disk — pass the same server timestamp
        try:
            _update_submission_file_status(s, action, reviewer, reason, reviewed_at=s.reviewed_at)
        except Exception as e:
            logger.warning(f"Could not update submission file: {e}")

        # Stamp Excel on approve — write supervisor name + approval time into correct cells
        if action == "approve":
            try:
                workbook_map = app.config.get("WORKBOOK_MAP", WORKBOOK_MAP)
                template_name = workbook_map.get(s.slug, "FMS.xlsx")
                approval_time_str = s.reviewed_at.strftime("%Y-%m-%d %H:%M")
                from processor import add_supervisor_approval
                add_supervisor_approval(
                    s.batch_no, s.checklist_no, reviewer,
                    s.slug, template_name,
                    approval_time=approval_time_str
                )
            except Exception as e:
                logger.warning(f"Excel approval stamp failed: {e}")
        try:
            db.session.commit()
            return jsonify({"message": f"Submission {action}d successfully", "status": s.verify_status})
        except Exception as e:
            logger.error(f"Review commit error: {e}")
            return jsonify({"error": "Failed to save review"}), 500

    @app.route("/api/supervisor/preview/<batch_id>/<slug>")
    @login_required
    def preview_excel(batch_id, slug):
        """
        Preview Excel for a given batch+slug.
        Tries processor.get_excel_preview() first; falls back to direct
        openpyxl read (ported from the original app.py) if the function
        doesn't exist or returns None.
        """
        from pathlib import Path

        workbook_map = app.config.get("WORKBOOK_MAP", WORKBOOK_MAP)
        _base_dir = Path(__file__).resolve().parent
        _active_cfg = app.config.get("ACTIVE_DIR", "data/active")
        active_dir = Path(_active_cfg) if Path(_active_cfg).is_absolute() else _base_dir / _active_cfg

        # Sequence number for column highlighting (optional, passed as ?seq=N)
        sequence = request.args.get("seq", "1")

        # --- Primary path: delegate to processor ---
        if processor_module and hasattr(processor_module, "get_excel_preview"):
            try:
                preview_data = processor_module.get_excel_preview(batch_id, slug)
                if preview_data is not None:
                    return jsonify(preview_data)
            except Exception as e:
                logger.warning(f"processor.get_excel_preview failed, falling back: {e}")

        # --- Fallback: inline openpyxl logic (from original app.py) ---
        template_name = workbook_map.get(slug, "FMS.xlsx")
        active_file = active_dir / f"{batch_id}_{template_name}"

        logger.debug(f"Preview fallback: checking {active_file}")

        if not active_file.exists():
            logger.debug("Direct file not found, searching active directory...")
            if active_dir.exists():
                for f in os.listdir(active_dir):
                    if f.startswith(batch_id) and f.endswith(".xlsx"):
                        active_file = active_dir / f
                        logger.debug(f"Found match: {f}")
                        break

        if not active_file.exists():
            logger.error(f"No Excel file found for {batch_id} in {active_dir}")
            return jsonify({"error": f"No Excel file found for {batch_id}"}), 404

        try:
            import openpyxl
            from openpyxl.utils import column_index_from_string
            wb = openpyxl.load_workbook(active_file, data_only=True)

            # Pick the right sheet — prefer the active one, but some workbooks
            # have the data on a non-default sheet (e.g. machine-named tabs)
            ws = wb.active

            # Scan enough rows/cols to cover all checklist types
            max_row = ws.max_row or 65
            max_col = ws.max_column or 14
            # Cap to reasonable limits; expand slightly beyond sheet bounds
            max_row = max(max_row + 2, 65)
            max_col = max(max_col + 1, 14)

            # Work out which 1-based column index belongs to this sequence
            from excel_maps import CHECKLIST_REGISTRY
            active_col_idx = None
            reg = CHECKLIST_REGISTRY.get(slug)
            if reg:
                col_letter = reg["cols"].get(str(sequence))
                if col_letter:
                    try:
                        active_col_idx = column_index_from_string(col_letter)
                    except Exception:
                        pass

            preview_data = []
            for r_idx in range(1, max_row + 1):
                row_cells = []
                for c_idx in range(1, max_col + 1):
                    val = ws.cell(row=r_idx, column=c_idx).value
                    # Normalise: strip None, convert everything to string
                    if val is None:
                        row_cells.append("")
                    else:
                        row_cells.append(str(val).strip())
                preview_data.append({"index": r_idx, "cells": row_cells})

            return jsonify({"batch": batch_id, "rows": preview_data, "slug": slug,
                            "active_col": active_col_idx})

        except Exception as e:
            logger.error(f"Excel read error: {e}")
            return jsonify({"error": f"Excel Error: {str(e)}"}), 500

    @app.route("/api/supervisor/download/<batch_id>/<slug>")
    @login_required
    def download_excel(batch_id, slug):
        """Download the actual Excel file for a batch+slug."""
        from pathlib import Path
        from flask import send_file

        workbook_map = app.config.get("WORKBOOK_MAP", WORKBOOK_MAP)
        _base_dir = Path(__file__).resolve().parent
        _active_cfg = app.config.get("ACTIVE_DIR", "data/active")
        active_dir = Path(_active_cfg) if Path(_active_cfg).is_absolute() else _base_dir / _active_cfg

        template_name = workbook_map.get(slug, "FMS.xlsx")
        active_file = active_dir / f"{batch_id}_{template_name}"

        if not active_file.exists():
            # Search for any matching file
            if active_dir.exists():
                for f in os.listdir(active_dir):
                    if f.startswith(batch_id) and f.endswith(".xlsx"):
                        active_file = active_dir / f
                        break

        if not active_file.exists():
            return jsonify({"error": f"No Excel file found for {batch_id}"}), 404

        return send_file(
            active_file,
            as_attachment=True,
            download_name=active_file.name,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    @app.route("/api/checklists/approve", methods=["POST"])
    @login_required
    @role_required("Admin", "Supervisor")
    def approve_checklist():
        data = request.json or {}
        batch = data.get("batch_id")
        seq = data.get("sequence")
        approver = session.get("user", {}).get("name", data.get("approver", "Supervisor"))
        slug = data.get("slug")

        workbook_map = app.config.get("WORKBOOK_MAP", WORKBOOK_MAP)
        template_name = workbook_map.get(slug, "FMS.xlsx")

        if not batch or not seq or not slug:
            return jsonify({"error": "Missing required fields"}), 400

        try:
            from processor import add_supervisor_approval
            result = add_supervisor_approval(batch, seq, approver, slug, template_name)

            if "Error" in result:
                return jsonify({"error": result}), 500

            return jsonify({"message": result})
        except Exception as e:
            logger.error(f"Approval error: {e}")
            return jsonify({"error": f"Approval failed: {str(e)}"}), 500


def register_error_handlers(app):
    """Register error handlers."""

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Bad request"}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Unauthorized"}), 401

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"error": "Forbidden"}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def internal_error(e):
        logger.error(f"Internal error: {e}")
        return jsonify({"error": "Internal server error"}), 500


# ============ APP INITIALIZATION ============

# Workaround for older Werkzeug versions
try:
    import werkzeug
    if not hasattr(werkzeug, "__version__"):
        werkzeug.__version__ = "3"
except ImportError:
    pass

if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=True)