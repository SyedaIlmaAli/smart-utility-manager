from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Group, GroupMember, GroupInvitation, User
from datetime import datetime, timedelta
import uuid

def gen_uuid():
    return str(uuid.uuid4())

group_bp = Blueprint("groups", __name__, url_prefix="/groups")

# ---------------------------
# Create a new group
# ---------------------------
@group_bp.route("/create", methods=["POST"])
@jwt_required()
def create_group():
    data = request.get_json() or {}
    group_name = data.get("group_name")
    user_id = get_jwt_identity()

    if not group_name or not group_name.strip():
        return jsonify({"error": "group_name is required"}), 400

    # create group
    group = Group(
        group_id=gen_uuid(),
        group_name=group_name.strip(),
        created_by=user_id
    )
    db.session.add(group)

    # auto-join creator as admin
    member = GroupMember(
        id=gen_uuid(),
        group_id=group.group_id,
        user_id=user_id,
        role="admin"
    )
    db.session.add(member)
    db.session.commit()

    return jsonify({
        "message": "Group created",
        "group_id": group.group_id,
        "group_name": group.group_name
    }), 201

# ---------------------------
# List groups for current user
# ---------------------------
@group_bp.route("/", methods=["GET"])
@jwt_required()
def get_groups():
    user_id = get_jwt_identity()
    memberships = GroupMember.query.filter_by(user_id=user_id).all()
    groups = []
    for m in memberships:
        g = Group.query.filter_by(group_id=m.group_id).first()
        if g:
            groups.append({
                "group_id": g.group_id,
                "group_name": g.group_name,
                "role": m.role,
                "created_at": g.created_at
            })
    return jsonify(groups), 200

# ---------------------------
# Get single group info
# ---------------------------
@group_bp.route("/<group_id>", methods=["GET"])
@jwt_required()
def get_group(group_id):
    user_id = get_jwt_identity()
    group = Group.query.filter_by(group_id=group_id).first()
    if not group:
        return jsonify({"error": "Group not found"}), 404

    membership = GroupMember.query.filter_by(group_id=group_id, user_id=user_id).first()
    if not membership:
        return jsonify({"error": "You are not a member of this group"}), 403

    return jsonify({
        "group_id": group.group_id,
        "group_name": group.group_name,
        "created_by": group.created_by,
        "created_at": group.created_at,
        "role": membership.role
    }), 200

# ---------------------------
# Invite user to group
# ---------------------------
@group_bp.route("/invite", methods=["POST"])
@jwt_required()
def invite_user():
    data = request.get_json() or {}
    group_id = data.get("group_id")
    email = data.get("email")
    phone = data.get("phone")
    role = data.get("role", "member").lower()

    if role not in ["admin", "member"]:
        return jsonify({"error": "role must be 'admin' or 'member'"}), 400

    user_id = get_jwt_identity()
    group = Group.query.filter_by(group_id=group_id).first()
    if not group:
        return jsonify({"error": "Group not found"}), 404

    membership = GroupMember.query.filter_by(group_id=group_id, user_id=user_id).first()
    if not membership or membership.role != "admin":
        return jsonify({"error": "Only admins can invite"}), 403

    if not email and not phone:
        return jsonify({"error": "Provide email or phone to invite"}), 400

    invite = GroupInvitation(
        token_id=gen_uuid(),
        group_id=group_id,
        inviter_id=user_id,
        invitee_email=email,
        invitee_phone=phone,
        role=role,
        expires_at=datetime.utcnow() + timedelta(days=7),
        used=False
    )
    db.session.add(invite)
    db.session.commit()

    return jsonify({
        "message": "Invite created",
        "invite_token": invite.token_id,
        "expires_at": invite.expires_at
    }), 201

# ---------------------------
# Accept invite
# ---------------------------
@group_bp.route("/join", methods=["POST"])
@jwt_required()
def join_group():
    data = request.get_json() or {}
    invite_token = data.get("invite_token")
    user_id = get_jwt_identity()

    if not invite_token:
        return jsonify({"error": "Invite token required"}), 400

    invite = GroupInvitation.query.filter_by(token_id=invite_token, used=False).first()
    if not invite:
        return jsonify({"error": "Invalid or expired invite"}), 404

    if invite.expires_at < datetime.utcnow():
        return jsonify({"error": "Invite expired"}), 400

    # add user to group
    member = GroupMember(
        id=gen_uuid(),
        group_id=invite.group_id,
        user_id=user_id,
        role=invite.role
    )
    db.session.add(member)

    # mark invite as used
    invite.used = True
    db.session.commit()

    return jsonify({"message": f"Joined group {invite.group_id} successfully"}), 200
