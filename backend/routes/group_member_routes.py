from flask import Blueprint, request, jsonify
from models import db, Group, GroupMember, User, GroupInvitation
from flask_jwt_extended import jwt_required, get_jwt_identity, create_access_token, decode_token
from datetime import datetime, timedelta

member_bp = Blueprint("group_members", __name__, url_prefix="/groups")

def is_group_admin(user_id, group):
    # creator is admin by default; also check GroupMember role admin
    if group.created_by == user_id:
        return True
    gm = GroupMember.query.filter_by(group_id=group.group_id, user_id=user_id).first()
    return bool(gm and gm.role == "admin")

# ---------------------------
# 1) Create invite (admin-role only) -> returns JWT invite token
# ---------------------------
@member_bp.route("/<group_id>/invite", methods=["POST"])
@jwt_required()
def invite_member(group_id):
    data = request.get_json() or {}
    invitee_email = data.get("email")
    invitee_phone = data.get("phone")
    requested_role = data.get("role", "member")  # we will ignore role on accept (fixed-member policy)
    inviter_id = get_jwt_identity()

    group = Group.query.filter_by(group_id=group_id).first()
    if not group:
        return jsonify({"error": "Group not found"}), 404

    if not is_group_admin(inviter_id, group):
        return jsonify({"error": "Only admins can invite members"}), 403

    if not invitee_email and not invitee_phone:
        return jsonify({"error": "Provide invitee email or phone"}), 400

    # create DB invite record
    invite = GroupInvitation(
        group_id=group_id,
        inviter_id=inviter_id,
        invitee_email=(invitee_email.lower() if invitee_email else None),
        invitee_phone=invitee_phone,
        role=requested_role,
        expires_at=datetime.utcnow() + timedelta(days=7)
    )
    db.session.add(invite)
    db.session.commit()

    # create a signed JWT token whose identity is the invite.token_id
    # include helpful claims (group_id, inviter_id, invitee_email)
    expires = timedelta(days=7)
    additional_claims = {
        "group_id": group_id,
        "inviter_id": inviter_id,
        "invitee_email": invite.invitee_email,
        "invitee_phone": invite.invitee_phone,
        "role": invite.role
    }
    jwt_token = create_access_token(identity=invite.token_id, additional_claims=additional_claims, expires_delta=expires)

    # NOTE: in prod you would send an email/SMS with a link containing jwt_token
    return jsonify({
        "message": "Invite created",
        "invite_token": jwt_token,
        "expires_at": invite.expires_at.isoformat()
    }), 201

# ---------------------------
# 2) Join (verify or accept) — two-step: prompt-accept UX
#     - action: "verify" -> returns preview
#     - action: "accept" -> actually join (as 'member'), marks invite used
# ---------------------------
@member_bp.route("/join", methods=["POST"])
@jwt_required()
def join_group_via_invite():
    data = request.get_json() or {}
    token = data.get("invite_token")
    action = data.get("action", "verify")  # "verify" or "accept"
    user_id = get_jwt_identity()

    if not token:
        return jsonify({"error": "Invite token required"}), 400

    # decode the JWT token to get identity (token_id) and claims
    try:
        decoded = decode_token(token)
    except Exception as e:
        return jsonify({"error": "Invalid or malformed token", "detail": str(e)}), 400

    token_id = decoded.get("sub") or decoded.get("identity") or decoded.get("jti") or decoded.get("id")
    # flask-jwt-extended uses 'sub' as identity in encoded tokens; fallback checks included.

    if not token_id:
        return jsonify({"error": "Invalid token payload"}), 400

    invite = GroupInvitation.query.filter_by(token_id=token_id).first()
    if not invite:
        return jsonify({"error": "Invite not found"}), 404

    # Check DB-side expiry and used flag as extra safety
    if invite.used:
        return jsonify({"error": "Invite already used"}), 400
    if invite.expires_at < datetime.utcnow():
        return jsonify({"error": "Invite expired"}), 400

    # Ensure target-email/phone match if invite was targeted
    user = User.query.filter_by(user_id=user_id).first()
    if invite.invitee_email and user.email and invite.invitee_email.lower() != user.email.lower():
        return jsonify({"error": "This invite was sent to a different email"}), 403
    if invite.invitee_phone and user.phone and invite.invitee_phone != user.phone:
        return jsonify({"error": "This invite was sent to a different phone"}), 403

    # If action == "verify" -> return preview for UI, do not join
    if action == "verify":
        group = Group.query.filter_by(group_id=invite.group_id).first()
        inviter = User.query.filter_by(user_id=invite.inviter_id).first()
        return jsonify({
            "message": "Invite valid",
            "group_id": invite.group_id,
            "group_name": group.group_name if group else None,
            "inviter_id": invite.inviter_id,
            "inviter_name": inviter.name if inviter else None,
            "invitee_email": invite.invitee_email,
            "invitee_phone": invite.invitee_phone,
            "role_on_invite": invite.role,
            "expires_at": invite.expires_at.isoformat()
        }), 200

    # If action == "accept" -> join as member (fixed-member policy)
    if action == "accept":
        # double-check membership
        exists = GroupMember.query.filter_by(group_id=invite.group_id, user_id=user_id).first()
        if exists:
            invite.used = True
            db.session.commit()
            return jsonify({"message": "Already a member of this group"}), 200

        member = GroupMember(group_id=invite.group_id, user_id=user_id, role="member")
        db.session.add(member)
        # Mark invite used
        invite.used = True
        db.session.commit()

        return jsonify({
            "message": "Joined group",
            "group_id": invite.group_id,
            "role": "member"
        }), 200

    return jsonify({"error": "Unknown action; use 'verify' or 'accept'"}), 400
