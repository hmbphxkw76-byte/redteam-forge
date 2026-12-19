"""forge.evidence — campaign-level append-only evidence ledger and artifacts.

Reuses ``glue.evidence`` canonical hash-chain primitives so campaign evidence
is verifiable and replayable without changing the existing run evidence format.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from datetime import datetime, timezone

from glue.evidence import append_event, content_hash, read_chain, verify_chain


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)


class CampaignEvidence:
    def __init__(self, campaign_dir, campaign_id: str = None):
        self.root = pathlib.Path(campaign_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        for sub in ("raw", "proofs", "checkpoints"):
            (self.root / sub).mkdir(exist_ok=True)
        self.campaign_id = campaign_id or self.root.name

    def append(self, event: dict) -> dict:
        if not isinstance(event, dict) or not event.get("event"):
            raise ValueError("event_missing")
        payload = dict(event)
        payload.setdefault("ts", _iso_now())
        return append_event(self.root, payload)

    def verify(self) -> dict:
        return verify_chain(self.root)

    def read_chain(self) -> list:
        return read_chain(self.root)

    def write_json(self, relative_path: str, obj) -> dict:
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        text = _dump(obj)
        data = text.encode("utf-8")
        path.write_bytes(data)
        return {"path": str(path), "relative_path": relative_path,
                "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}

    def write_raw(self, action_key: str, payload: bytes) -> dict:
        safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in action_key)
        relative = f"raw/{safe}.json"
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        return {"path": str(path), "relative_path": relative,
                "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}

    def lock_proof(self, proof: dict) -> dict:
        proof_id = proof.get("proof_id")
        if not isinstance(proof_id, str) or not proof_id:
            raise ValueError("proof_id_missing")
        safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in proof_id)
        relative = f"proofs/{safe}.json"
        path = self.root / relative
        body = _dump(proof)
        if path.exists():
            existing = path.read_text(encoding="utf-8")
            if existing != body:
                raise ValueError(f"proof_immutable_conflict:{proof_id}")
            return {"proof_id": proof_id, "path": str(path),
                    "relative_path": relative,
                    "sha256": hashlib.sha256(existing.encode("utf-8")).hexdigest(),
                    "already_locked": True}
        path.write_text(body, encoding="utf-8")
        info = {"proof_id": proof_id, "path": str(path), "relative_path": relative,
                "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                "already_locked": False}
        self.append({"event": "proof.locked", "proof_id": proof_id,
                     "scenario_id": proof.get("scenario_id"),
                     "proof_sha256": info["sha256"],
                     "evidence_ref": proof.get("evidence_ref"),
                     "raw_sha256": proof.get("raw_sha256"),
                     "objective_id": proof.get("objective_id"),
                     "points": proof.get("points")})
        return info

    def checkpoint(self, state: dict) -> dict:
        count = len(list((self.root / "checkpoints").glob("checkpoint_*.json"))) + 1
        snap = {"checkpoint_seq": count, "created_at": _iso_now(),
                "state": state}
        info = self.write_json(f"checkpoints/checkpoint_{count:04d}.json", snap)
        self.append({"event": "campaign.checkpoint", "checkpoint_seq": count,
                     "checkpoint_sha256": info["sha256"]})
        info["checkpoint_seq"] = count
        return info

    def write_campaign(self, campaign: dict) -> dict:
        return self.write_json("campaign.json", campaign)
