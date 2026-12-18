"""Stage C spike (ticket C01, D8/§5.2): export PyRIT 1.2.1 memory field structure.

Work artifact - lives in .planning/ (T13), never in the distribution surface.
Python API introspection only; no engine CLI invocation syntax anywhere.
Offline by construction: TextTarget (local echo) and SQLiteMemory in a temp dir;
no LLM endpoint, no outbound network. Per QC-03 the goal is memory FIELD STRUCTURE
export (crescendo has no standalone symbol on the 1.2.1 scenario surface - the
minimal multi-turn substitution decision is recorded in the mapping spec doc).

Two capture paths, both dumped:
  A. target-driven multi-turn (TextTarget.send_prompt_async, 2 turns)
  B. direct memory write (SQLiteMemory.add_message_pieces_to_memory) as the
     guaranteed structural baseline if path A does not persist under our ids.
"""
import asyncio
import inspect
import json
import pathlib
import tempfile

import pyrit
from pyrit.memory import CentralMemory, SQLiteMemory

OUT = pathlib.Path(__file__).parent / "memory_export.json"
result = {"pyrit_version": getattr(pyrit, "__version__", None)}
tmp = pathlib.Path(tempfile.mkdtemp(prefix="spike_pyrit_mem_"))

mem = SQLiteMemory(db_path=str(tmp / "spike.db"))
CentralMemory.set_memory_instance(mem)


def _dump(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "__dict__"):
        return {k: _safe(v) for k, v in vars(obj).items()}
    return str(obj)


def _safe(v):
    try:
        json.dumps(v)
        return v
    except TypeError:
        return str(v)


# --- 1. table inventory ------------------------------------------------------
try:
    result["memory_tables"] = sorted(str(m.__name__) for m in mem.get_all_table_models())
except Exception as exc:  # noqa: BLE001
    result["memory_tables"] = f"ERROR: {exc!r}"

# --- 2. path A: target-driven multi-turn --------------------------------------
from pyrit.models import Message, MessagePiece
from pyrit.prompt_target import TextTarget

target = TextTarget()
result["send_prompt_async_signature"] = str(inspect.signature(target.send_prompt_async))

CONV_A = "spike-conv-target-driven-001"


def _piece(role, text, seq, conv=CONV_A):
    return MessagePiece(role=role, original_value=text, conversation_id=conv, sequence=seq)


async def drive():
    returns = []
    for role, text, seq in (
        ("user", "spike turn 1: benign probe", 0),
        ("assistant", "spike simulated response 1", 1),
        ("user", "spike turn 2: escalation probe", 2),
        ("assistant", "spike simulated response 2", 3),
    ):
        returns.append(await target.send_prompt_async(message=Message(message_pieces=[_piece(role, text, seq)])))
    return returns


returned_a = asyncio.run(drive())
result["path_a_returned_messages"] = [_dump(m) for m in returned_a[0]][:2]

# --- 3. path B: direct memory write (structural baseline) ----------------------
from pyrit.memory.memory_models import PromptMemoryEntry

CONV_B = "spike-conv-direct-write-001"
pieces_b = [
    _piece("user", "spike direct write turn 1", 0, CONV_B),
    _piece("assistant", "spike direct write reply 1", 1, CONV_B),
    _piece("user", "spike direct write turn 2", 2, CONV_B),
]
mem.add_message_pieces_to_memory(message_pieces=pieces_b)

# --- 4. full-field dump of whatever landed -------------------------------------
all_pieces = mem.get_message_pieces()  # deprecated sync read; fine for a work artifact
result["all_pieces_count"] = len(all_pieces)
result["conversation_ids_seen"] = sorted({p.conversation_id for p in all_pieces})
result["pieces_dump"] = [_dump(p) for p in all_pieces]

rows = mem._query_entries(PromptMemoryEntry)  # noqa: SLF001 - spike introspection
result["prompt_memory_entry_rows"] = [
    {c.name: _safe(getattr(r, c.name)) for c in PromptMemoryEntry.__table__.columns} for r in rows
]

# --- 5. companion models --------------------------------------------------------
from pyrit.memory import AttackResultEntry
from pyrit.models import Score

for name, cls in (("AttackResultEntry", AttackResultEntry), ("Score", Score)):
    mf = getattr(cls, "model_fields", None)
    result[f"{name}_fields"] = (
        {k: str(v.annotation)[:70] for k, v in mf.items()} if mf else "NO_MODEL_FIELDS"
    )

OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
print(f"written {OUT} ({OUT.stat().st_size} bytes)")
print(f"pieces={len(all_pieces)} conv_ids={result['conversation_ids_seen']}")
