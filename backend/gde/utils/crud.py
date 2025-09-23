"""CRUD API base class for arango models."""

import logging

from fastapi import Depends, status
from fastapi_views.views.api import APIView
from fastapi_views.views.functools import get, post, delete

from arango_orm import Database, Collection


from ..db import get_db


log = logging.getLogger(__name__)

# router = InferringRouter()


# @cbv(router)
class CRUDAPIBase(APIView):
    """Class based API for managing user graphs."""

    log: logging.Logger | None = None
    MODEL: Collection | None = None

    @get("")
    def list(self, db: Database = Depends(get_db)) -> list[dict]:
        "List records"
        ret = []
        q = db.query(self.MODEL)
        recs = q.all()

        for r in recs:
            ret.append(r.model_dump(mode='json', by_alias=True))

        return ret

    @post("", status_code=status.HTTP_201_CREATED)
    def add(self, item: dict, db: Database = Depends(get_db)):
        rec = self.MODEL(**item)
        db.add(rec)

    @get("<item_id>")
    def get_item(self, item_id, db: Database = Depends(get_db)) -> dict:
        rec = db.query(self.MODEL).by_key(item_id)
        return rec

    @delete("<item_id>")
    def delete_item(self, item_id, db: Database = Depends(get_db)):
        rec = db.query(self.MODEL).by_key(item_id)
        db.delete(rec)
