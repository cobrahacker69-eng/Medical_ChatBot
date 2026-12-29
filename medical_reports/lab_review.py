"""Revision-checked edits held only on the owned temporary record."""
from uuid import uuid4
import unicodedata
from .labs import Fields, Result, generate, LIMIT, FIELDS
from .store import IntakeError


def snapshot(row,selected):
    items=row.labs or {}
    if selected is not None and selected not in items:
        raise IntakeError(404,"Result unavailable.")
    return dict(document_id=str(row.meta.document_id),revision=row.lab_revision,
                generated=row.labs is not None,partial=row.lab_partial,
                items=[dict(id=k,**v.public()) for k,v in items.items() if selected is None or k==selected])


def apply(row,data):
    action,rev,key,fields=(data[k] for k in ("action","revision","id","fields"))
    if type(rev) is not int or rev!=row.lab_revision:
        raise IntakeError(409,"Review changed. Reopen this document.")
    if type(action) is not str or type(key) is not str or type(fields) is not dict:
        raise IntakeError(400,"Invalid action.")
    if action in ("generate","manual","clear") and key:
        raise IntakeError(400,"Unexpected selection.")
    if action not in ("correct","manual","acknowledge") and fields:
        raise IntakeError(400,"Unexpected fields.")
    if action=="generate" and row.labs is None:
        row.labs,row.lab_partial=generate(row.results)
    elif row.labs is None or action=="generate":
        raise IntakeError(409,"Check the current review.")
    elif action=="clear":
        row.labs=None
        row.lab_partial=False
    else:
        item=row.labs.get(key)
        if action!="manual" and not item:
            raise IntakeError(404,"Result unavailable.")
        if item and item.state=="rejected":
            raise IntakeError(409,"Rejected rows are locked.")
        if action in ("correct","manual"):
            expected=set(FIELDS)
            if action=="manual":
                expected.update(("page","note"))
            if set(fields)!=expected or any(type(v) is not str or len(v)>96 or
                    any(unicodedata.category(c).startswith("C") for c in v) for v in fields.values()):
                raise IntakeError(400,"Use plain text up to 96 characters per field.")
            values=Fields(*(fields[f].strip() for f in FIELDS))
            issues=values.parse()["issues"]
            if any("Missing" not in issue or ("value" in issue and values.value) for issue in issues):
                raise IntakeError(400,"Check value, unit, interval and flag. Clear unreadable fields.")
            if action=="manual":
                page,note=fields["page"].strip(),fields["note"].strip()
                if issues or not (page or note) or page and (not page.isascii() or not page.isdigit()
                        or not 1<=int(page)<=len(row.results)):
                    raise IntakeError(400,"Enter a complete measurement and a valid source page or note.")
                if len(row.labs)>=LIMIT:
                    raise IntakeError(409,"Result limit reached.")
                row.labs[uuid4().hex]=Result(values,int(page) if page else None,"","manual","",False,note=note)
            else:
                item.acknowledged_revision=None
                item.correction=values
                item.state="user_corrected"
        elif action=="acknowledge":
            if (set(fields)!={"compared","page"} or fields["compared"] is not True
                    or fields["page"]!=str(item.page or "") or not item.public()["can_acknowledge"]):
                raise IntakeError(409,"Check the source page and resolve every field first.")
            item.acknowledged_revision=rev+1
            item.state="source_acknowledged"
        elif action=="confirm":
            if item.acknowledged_revision is None:
                raise IntakeError(409,"Compare this row with the original and acknowledge it first.")
            if item.state=="user_confirmed" or item.public()["current"]["issues"]:
                raise IntakeError(409,"Resolve missing fields or reject this row.")
            item.state="user_confirmed"
        elif action=="reject":
            item.acknowledged_revision=None
            item.state="rejected"
        else:
            raise IntakeError(400,"Unknown review action.")
    row.lab_revision+=1
