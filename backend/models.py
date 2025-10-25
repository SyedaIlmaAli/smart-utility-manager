from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import uuid

db = SQLAlchemy()

def gen_uuid():
    return str(uuid.uuid4())

# -------------------------------
# 1. User Table
# -------------------------------
class User(db.Model):
    __tablename__ = "users"
    user_id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    phone = db.Column(db.String(20), unique=True, nullable=True)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = {"extend_existing": True}


# -------------------------------
# 2. Group Table
# -------------------------------
class Group(db.Model):
    __tablename__ = "groups"
    group_id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    group_name = db.Column(db.String(150), nullable=False)
    created_by = db.Column(db.String(36), db.ForeignKey("users.user_id"), nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="PKR")  # ✅ add this
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = {"extend_existing": True}

# -------------------------------
# 3. Group Invitation Table
# -------------------------------
class GroupInvitation(db.Model):
    __tablename__ = "group_invitations"
    token_id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    group_id = db.Column(db.String(36), db.ForeignKey("groups.group_id"), nullable=False)
    inviter_id = db.Column(db.String(36), db.ForeignKey("users.user_id"), nullable=False)
    invitee_email = db.Column(db.String(120), nullable=True)
    invitee_phone = db.Column(db.String(20), nullable=True)
    role = db.Column(db.String(50), default="member")
    expires_at = db.Column(db.DateTime, default=lambda: datetime.utcnow() + timedelta(days=7))
    used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = {"extend_existing": True}


# -------------------------------
# 4. Group Members Table
# -------------------------------
class GroupMember(db.Model):
    __tablename__ = "group_members"
    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    group_id = db.Column(db.String(36), db.ForeignKey("groups.group_id"), nullable=False)
    user_id = db.Column(db.String(36), db.ForeignKey("users.user_id"), nullable=False)
    role = db.Column(db.String(50), default="member")
    __table_args__ = {"extend_existing": True}


# -------------------------------
# 5. Expense Table
# -------------------------------
class Expense(db.Model):
    __tablename__ = "expenses"
    expense_id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    group_id = db.Column(db.String(36), db.ForeignKey("groups.group_id"), nullable=False)
    added_by_user_id = db.Column(db.String(36), db.ForeignKey("users.user_id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="PKR")
    category = db.Column(db.String(100), nullable=True)
    split_type = db.Column(db.String(50), default="equal")
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = {"extend_existing": True}


# -------------------------------
# 6. Expense Participants Table
# -------------------------------
class ExpenseParticipant(db.Model):
    __tablename__ = "expense_participants"
    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    expense_id = db.Column(db.String(36), db.ForeignKey("expenses.expense_id"), nullable=False)
    user_id = db.Column(db.String(36), db.ForeignKey("users.user_id"), nullable=False)
    amount_owed = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default="pending")
    __table_args__ = {"extend_existing": True}


# -------------------------------
# 7. Recurring Bills Table
# -------------------------------
class RecurringBill(db.Model):
    __tablename__ = "recurring_bills"
    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    group_id = db.Column(db.String(36), db.ForeignKey("groups.group_id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    estimated_amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="PKR")
    billing_cycle = db.Column(db.String(50), default="monthly")
    next_due_date = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = {"extend_existing": True}
