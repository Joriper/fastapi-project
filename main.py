from fastapi import FastAPI, Depends,HTTPException
from sqlalchemy.orm import Session
from models.models import *
from db.db import Base, engine, get_db
from sqlalchemy import create_engine, Column, Integer, String, JSON,DateTime,func
import jsonschema



class ObjectTable(Base):
    __tablename__ = "tapnext_object"
    id = Column(Integer, primary_key=True, index=True)
    version = Column(String, index=True)
    types = Column(String, index=True)
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=func.now())

class SchemaTable(Base):
    __tablename__ = "tapnext_schema"
    id = Column(Integer, primary_key=True, index=True)
    version = Column(String, index=True)
    types = Column(String, index=True)
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=func.now())


class RuleTable(Base):
    __tablename__ = "tapnext_rules"
    id = Column(Integer, primary_key=True)
    rule_name = Column(String, index=True)       
    version = Column(String, index=True)     
    event = Column(String, nullable=False)          
    condition = Column(JSON, nullable=False)        
    types = Column(String, nullable=False)          
    action = Column(JSON, nullable=False)           
    created_at = Column(DateTime, default=func.now())





app = FastAPI()

Base.metadata.create_all(bind=engine)



##################### SCHEMA ####################


@app.post("/new-schema/")
def create_schema(data:CreateSchema,db=Depends(get_db)):
    result = SchemaTable(
        version=data.version,
        types=data.types,
        data=data.details
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return {"status":"OK","message":"Schema created","data":result}


@app.post("/new-rule/")
def create_rule(data:CreateRule,db=Depends(get_db)):
    result = RuleTable(
        rule_name=data.rule_name,
        event=data.event,
        version=data.version,
        types=data.types,
        condition=data.condition,
        action=data.action
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return {"status":"OK","message":"Rule Created","data":result}    




def database_rule(rules,data):
    cx = rules.condition
    if cx.get("db_check") == True:
        customer = db.query(ObjectTable).filter(ObjectTable.data['email']==data['data']['email']).first()
        if customer:
            raise HTTPException(status_code=422,detail="Already Registed the object")
    return None
    

# def rule_chain_list(lists,rule,data):
#     passed = []
#     if rule.rule_name in lists:
#         cond = rule.condition
        
#         for i in cond.keys():
#             if i == data['firstname']:
#                 for x,y in cond[i].items():
#                     if x == "include":
#                         return y in data['firstname']
                        




def check_rule(rules,data):

    for f in rules:
        match_count = 0
        total_conditions = 0

        cx = f.condition
        fields = cx.keys()


        for field_name, operators in cx.items():
            total_conditions += 1
            field_val = data.data.get(field_name)

            if field_val is None:
                break

            field_pass = True
            for op, target in operators.items():
                if op == "endswith":
                    if not (isinstance(field_val, str) and field_val.endswith(target)):
                        field_pass = False
                        break

                elif op == "include":
                    if not (isinstance(field_val, str) and target in field_val):
                        field_pass = False
                        break

                elif op == "notinclude":
                    if not (isinstance(field_val, str) and target not in field_val):
                        field_pass = False
                        break

            if field_pass:
                match_count += 1
            else:
                break

        if match_count == total_conditions and total_conditions > 0:
            return {"eval": 1, "status": True}       


    return {"eval":1,"status":False}

@app.get("/object/{id}")
async def get_object(id:str,db=Depends(get_db)):
    user = db.query(ObjectTable).filter_by(id=id).all()
    return {"status":"OK","objects":user}


@app.post("/object/")
async def create_object(data:CreateObject,db=Depends(get_db)):
    
    s = db.query(SchemaTable).filter_by(types=data.types,version=data.version).first()
    if not s:
        raise HTTPException(status_code=400,detail="Unknown schema")

    try:
        jsonschema.validate(data.data,schema=s.data)
    except Exception as e:
        raise HTTPException(status_code=422,detail="Schema not validated")

    rules = db.query(RuleTable).filter_by(types = data.types,version=data.version,rule_name=data.rule_name).all()
    

    ############ applying rule chan ##############
    rule_include = []
    for i in rules:
        cond = i.condition or {}
        if data.dict().get("chaining_list"):
            rule_chain_list(data.chaining_list,i,data)


    ############# end #########################



    for i in rules:
        cond = i.condition or {}
        if cond.get("db_check") == True:
            return database_rule(i,data)
    


    if check_rule(rules,data)['status'] == True:

        result = ObjectTable(
            version=data.version,
            types=data.types,
            data=data.data
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return {"status":"OK","message":"Object created","id":result.id,"version":result.version,"types":result.types,"data":result.data}
    else:
        raise HTTPException(status_code=400,detail="Rule violation error")



@app.put("/object/{id}")
async def update_object(id:str,data:UpdateObject,db=Depends(get_db)):
    obj = db.query(ObjectTable).filter_by(id=id).first()
    schma = db.query(SchemaTable).filter_by(types=data.types,version=data.version).first()

    if not schema:
        raise HTTPException(status_code=400, detail="Schema not present")

    if obj  == None:
        raise HTTPException(status_code=404, detail="Failed to update object or object not found")
    if data.version is not None:
        obj.version = data.version
    if data.types is not None:
        obj.types = data.types
    if data.data is not None:
        obj.data = data.data
    db.commit()
    db.refresh(obj)
    return {"status":"OK","message":"Object Updated","data":obj}

@app.delete("/object/{id}")
async def delete_object(id:str,db=Depends(get_db)):
    obj = db.query(ObjectTable).filter_by(id=id).first()
    db.delete(obj)
    db.commit()
    return {"status":"OK","message":"Object Deleted","id":id}


@app.get("/schema/{types}")
async def get_schema(types:str,db=Depends(get_db)):
    result = db.query(SchemaTable).filter_by(types=types).all()
    return {"status":"OK","message":"Success","data":result}

@app.get("/rule/{rule_name}")
async def get_rule(rule_name:str,db=Depends(get_db)):
    result = db.query(RuleTable).filter_by(rule_name=rule_name).all()
    return {"status":"OK","message":"Available rules","data":result}


@app.get("/all-schema/")
async def get_all_schema(db=Depends(get_db)):
    result = db.query(SchemaTable).all()
    return {"status":"OK","message":"Available Schemas","data":result}

@app.delete("/delete-rule/{id}")
async def delete_rule(id:str,db=Depends(get_db)):
    result = db.query(RuleTable).filter_by(id=id)
    result.delete()
    db.commit()
    return {"status":"OK","message":"Deleted successfully","id":id}

@app.get("/get-rule/")
async def get_all_rules(db=Depends(get_db)):
    result = db.query(RuleTable).all()
    return {"status":"OK","message":"Deleted successfully","id":result}
