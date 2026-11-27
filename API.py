#-------IMPORTING LIBRARIES--------------#
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel, Field
from typing import Literal

import json
import os
import hashlib
import hmac
import secrets

#------------#
app = FastAPI()
#------------#

#------INITIALIAZING JSON FILES(WHO IS JSON?)----------#
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
#print(BASE_FOLDER)
STUDENT_FILE = os.path.join(BASE_FOLDER,"students.json")
#print(STUDENT_FILE)
ADMIN_FILE = os.path.join(BASE_FOLDER,"admins.json")
#print(ADMIN_FILE)
ISSUES_FILE = os.path.join(BASE_FOLDER,"issues.json")
#print(ISSUES_FILE)
COMMENTS_FILE = os.path.join(BASE_FOLDER,"comments.json")
AUTH_FILE = os.path.join(BASE_FOLDER,"auth.json")
PEPPER = os.environ.get("FIXIT_PEPPER", "fixitdesk-dev-pepper").encode("utf-8")

intial_students = [
    {"roll":"IC2026001","banned":False,"subscribed_to":[]},
    {"roll":"IC2026006","banned":False,"subscribed_to":[0]},
    {"roll":"BC2026029","banned":False,"subscribed_to":[]},
    {"roll":"IC2026052","banned":False,"subscribed_to":[]}
]

intial_admins = [
    {"roll":"EXT001","name":"Vikas KP","subscribed_to":[]},
    {"roll":"EXT002","name":"Cmde. Sridhar","subscribed_to":[]}
]
intial_issues = [
    {"uid":0,"author":"IC2026006","title":"Readywire not working","body":"","status":"open","subs":["IC2026006"]}
]

initial_comment = [
     {"roll":"IC2026006","uid":0,"body":"","solution":False,"comment_no":1,"votes":[]}
]
#-----HELPER FUNCTIONS-----#
def student_exists(roll_no:str) -> bool:
    if not os.path.exists(STUDENT_FILE):
        with open(STUDENT_FILE,"w",encoding="utf-8") as file:
            json.dump(intial_students,file,indent=2)

    with open(STUDENT_FILE,"r",encoding="utf-8") as file:
        student_list = json.load(file)
        for student in student_list:
            if(roll_no == student.get("roll")):
                return True 
    return False

def is_banned(roll_no: str) -> bool:
    if not os.path.exists(STUDENT_FILE):
        with open(STUDENT_FILE,"w",encoding="utf-8") as file:
            json.dump(intial_students,file,indent=2)
    
    with open(STUDENT_FILE, "r", encoding="utf-8") as file:
        student_list = json.load(file)
    for student in student_list:
        if student.get("roll") == roll_no:
            return student["banned"]
    return False

def issue_exists(uid:int) -> bool:
    if not os.path.exists(ISSUES_FILE):
            with open(ISSUES_FILE,"w",encoding="utf-8") as file:
                json.dump(intial_issues,file,indent=2)

    with open(ISSUES_FILE,"r",encoding="utf-8") as file:
        issue_list = json.load(file)
        for issue in issue_list:
            if(uid == issue.get("uid")):
                return True
    return False

def issue_is_open(uid:int) -> bool:
    with open(ISSUES_FILE,"r",encoding="utf-8") as file:
        issue_list = json.load(file)
    for issue in issue_list:
        if issue["uid"] == uid:
            return issue["status"] == "open"
    return False

def new_issue_id() -> int:
    if not os.path.exists(ISSUES_FILE):
                with open(ISSUES_FILE,"w",encoding="utf-8") as file:
                    json.dump(intial_issues,file,indent=2)

    with open(ISSUES_FILE,"r",encoding="utf-8") as file:
            issue_list = json.load(file)
            return max((i["uid"] for i in issue_list), default=-1) + 1

def init_comment(comment: dict):
    if not os.path.exists(COMMENTS_FILE):
        with open(COMMENTS_FILE, "w", encoding="utf-8") as file:
            json.dump(initial_comment, file, indent=2)

    with open(COMMENTS_FILE, "r+", encoding="utf-8") as file:
        data = json.load(file)
        data.append(comment)
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)

def new_comment_id(uid:int) -> int:
    if not os.path.exists(COMMENTS_FILE):
        with open(COMMENTS_FILE, "w", encoding="utf-8") as file:
            json.dump(initial_comment, file, indent=2)

    with open(COMMENTS_FILE, "r", encoding="utf-8") as file:
        comment_list = json.load(file)
        numbers = []
        for c in comment_list:
            if c["uid"] == uid:
                numbers.append(c["comment_no"])
    return max(numbers, default=0) + 1

def admin_exists(roll_no:str) -> bool:
    if not os.path.exists(ADMIN_FILE):
        with open(ADMIN_FILE,"w",encoding="utf-8") as file:
            json.dump(intial_admins,file,indent=2)

    with open(ADMIN_FILE,"r",encoding="utf-8") as file:
        admin_list = json.load(file)
        for admin in admin_list:
            if(roll_no == admin.get("roll")):
                return True 
    return False

def validate_user(roll_no:str) -> str:
    if admin_exists(roll_no):
        return "admin"
    if student_exists(roll_no):
        return "student"
    return ""

def hash_roll(roll_no: str) -> str:
    return hmac.new(PEPPER, roll_no.strip().encode("utf-8"), hashlib.sha256).hexdigest()

def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8") + PEPPER, salt, 200_000)
    return salt.hex(), dk.hex()

def verify_password(password: str, salt_hex: str, hash_hex: str) -> bool:
    _, candidate = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(candidate, hash_hex)

def ensure_auth_file():
    if os.path.exists(AUTH_FILE):
        return
    records = []
    for path in (STUDENT_FILE, ADMIN_FILE):
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for u in json.load(f):
                    salt_hex, pw_hash = hash_password("password123")
                    records.append({
                        "roll_hash": hash_roll(u["roll"]),
                        "salt": salt_hex,
                        "password_hash": pw_hash,
                    })
    with open(AUTH_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

class Login_Request(BaseModel):
    roll: str = Field(min_length=1)
    password: str = Field(min_length=1)

@app.post("/login", description="Authenticate student or admin", status_code=200, tags=["auth"])
def login_user(req: Login_Request):
    ensure_auth_file()
    roll = req.roll.strip()
    role = validate_user(roll)
    if not role:
        raise HTTPException(status_code=401, detail="Invalid roll number or password.")

    target_hash = hash_roll(roll)
    with open(AUTH_FILE, "r", encoding="utf-8") as f:
        auth_list = json.load(f)

    for entry in auth_list:
        if hmac.compare_digest(entry["roll_hash"], target_hash):
            if verify_password(req.password, entry["salt"], entry["password_hash"]):
                return {"roll": roll, "role": role}
            break

    raise HTTPException(status_code=401, detail="Invalid roll number or password.")

class Password_Change(BaseModel):
    roll: str = Field(min_length=1)
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=4)

@app.patch("/change_password", description="Change password for a student or admin", status_code=200, tags=["auth"])
def change_password(req: Password_Change):
    ensure_auth_file()
    roll = req.roll.strip()
    if not validate_user(roll):
        raise HTTPException(status_code=404, detail="User does not exist.")

    target_hash = hash_roll(roll)
    with open(AUTH_FILE, "r+", encoding="utf-8") as f:
        auth_list = json.load(f)
        for entry in auth_list:
            if hmac.compare_digest(entry["roll_hash"], target_hash):
                if not verify_password(req.old_password, entry["salt"], entry["password_hash"]):
                    raise HTTPException(status_code=401, detail="Current password is incorrect.")
                salt_hex, pw_hash = hash_password(req.new_password)
                entry["salt"] = salt_hex
                entry["password_hash"] = pw_hash
                f.seek(0)
                f.truncate()
                json.dump(auth_list, f, indent=2)
                return "Password updated successfully!"

    raise HTTPException(status_code=404, detail="Auth record not found.")

@app.get("/user_info/{roll}", description="Get profile info for a student or admin", status_code=200, tags=["auth"])
def user_info(roll: str):
    roll = roll.strip()
    role = validate_user(roll)
    if not role:
        raise HTTPException(status_code=404, detail="User does not exist.")

    issue_exists(0)
    with open(ISSUES_FILE, "r", encoding="utf-8") as f:
        all_issues = json.load(f)
    raised_count = sum(1 for i in all_issues if i.get("author") == roll)

    if role == "admin":
        with open(ADMIN_FILE, "r", encoding="utf-8") as f:
            for a in json.load(f):
                if a.get("roll") == roll:
                    return {
                        "roll": roll,
                        "role": "admin",
                        "name": a.get("name", "Admin"),
                        "subscribed_count": len(a.get("subscribed_to", [])),
                        "raised_count": raised_count,
                    }
    else:
        with open(STUDENT_FILE, "r", encoding="utf-8") as f:
            for s in json.load(f):
                if s.get("roll") == roll:
                    return {
                        "roll": roll,
                        "role": "student",
                        "banned": s.get("banned", False),
                        "subscribed_count": len(s.get("subscribed_to", [])),
                        "raised_count": raised_count,
                    }
    raise HTTPException(status_code=404, detail="User does not exist.")

#---- STUDENT ENDPOINTS----#
#--------POSTING AN ISSUE--------------#
class Issue_Post(BaseModel):
    title: str = Field (min_length=3, max_length=100, examples=["Flush not working"])
    roll: str = Field(min_length=9, max_length=9)
    body: str = Field(min_length=5, examples=["Sir the flush is not working, please look into it"])
    tags: list[str] = Field(default_factory=list, examples=[["water", "maintenance"]])

@app.post("/post_issue",summary="post_an_issue",status_code=201,tags=["student"])
def post_issue(issue:Issue_Post):
    if is_banned(issue.roll):
        raise HTTPException(status_code=403, detail="You are banned and cannot post issues.")
    
    if(student_exists(issue.roll)):
        new_uid = new_issue_id()
        clean_tags = list(dict.fromkeys(t.strip().lower() for t in issue.tags if t and t.strip()))
        new_issue = {"uid":new_uid,"author":issue.roll,"title":issue.title,"body":issue.body,"status":"open","tags":clean_tags,"subs":[issue.roll]}
        with open(ISSUES_FILE, "r+",encoding="utf-8") as file:
            data = json.load(file)
            data.append(new_issue)
            file.seek(0)
            file.truncate()
            json.dump(data, file, indent=2)

        init_comment({"roll": issue.roll, "uid": new_uid, "body": issue.body,"solution": False, "comment_no": 1, "votes": []})

        with open(STUDENT_FILE, "r+", encoding="utf-8") as file:
            data = json.load(file)
            for student in data:
                if student["roll"] == issue.roll:
                    student["subscribed_to"].append(new_uid)
                    break
            file.seek(0)
            file.truncate()
            json.dump(data, file, indent=2)
        return new_issue
    else:
        raise HTTPException(status_code=404, detail="User Not Found. Contact admin to add user.")

#----------POSTING A COMMENT TO EXISITING ISSUE----------#
class Comment_Post(BaseModel):
    roll: str = Field(min_length=9, max_length=9)
    uid: int = Field(description="UID of issue you want to comment on",examples=[0])
    solution: bool = Field(default=False,description="Is your comment a solution to this problem?",examples=[False])
    body: str = Field(min_length=5,description="Enter your comment here")

@app.post("/post_comment",description="Posting a comment or solution to the issue",status_code=201,tags=["student"])
def post_comment(comment:Comment_Post):
    if is_banned(comment.roll):
        raise HTTPException(status_code=403, detail="You are banned and cannot comment.")
    if not student_exists(comment.roll):
        raise HTTPException(status_code=404, detail="User Not Found. Contact admin to add user.")
    if not issue_exists(comment.uid):
        raise HTTPException(status_code=404, detail="Issue Not Found.")
    if not issue_is_open(comment.uid):
        raise HTTPException(status_code=409, detail="Cannot comment on a closed issue.")

    new_comment = {"roll": comment.roll, "uid": comment.uid, "body": comment.body,"solution": comment.solution, "comment_no": new_comment_id(comment.uid), "votes":[]}

    with open(COMMENTS_FILE, "r+", encoding="utf-8") as file:
        data = json.load(file)
        data.append(new_comment)
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)
    return new_comment

#--------------SUBSCRIBE / UNSUBSCRIBE TO AN ISSUE-------------------#
"""When the user subscribes/unsubscribes, we change the STUDENT_FILE and the ISSUES_FILE"""
@app.patch("/subscribe",description="Subscribe to an issue",status_code=200,tags=["student"])
def subscribe(roll:str|None = None, uid:int|None = None):
    if(roll == None or not(student_exists(roll))):
        raise HTTPException(status_code=404, detail="User not Found. Contact admin to add user.")
    if is_banned(roll):
        raise HTTPException(status_code=403, detail="You are banned and cannot subscribe.")
    if(uid == None or not(issue_exists(uid))):
        raise HTTPException(status_code=404, detail="Issue Not Found.")
    if not issue_is_open(uid):
        raise HTTPException(status_code=409, detail="Cannot subscribe to a closed issue.")
    #Changing STUDENT_FILE:
    with open(STUDENT_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for student in data:
            if(student.get("roll") == roll):
                if(uid in student["subscribed_to"]):
                    return("user already subscribed")
                student["subscribed_to"].append(uid)
                break
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)

    #Changing ISSUES_FILE:
    with open(ISSUES_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for issue in data:
            if(issue.get("uid")==uid):
                if roll not in issue["subs"]:
                    issue["subs"].append(roll)
                break
        file.seek(0)
        file.truncate()
        json.dump(data,file,indent=2)

    return(f"Successfully subscribed {roll} to issue {uid}!")

@app.patch("/unsubscribe",description="Unsubscribe from an issue",status_code=200,tags=["student"])
def unsubscribe(roll:str|None = None, uid:int|None = None):
    if(roll == None or not(student_exists(roll))):
        raise HTTPException(status_code=404, detail="User not Found. Contact admin to add user.")
    if is_banned(roll):
        raise HTTPException(status_code=403, detail="You are banned and cannot unsubscribe.")
    if(uid == None or not(issue_exists(uid))):
        raise HTTPException(status_code=404, detail="Issue Not Found.")
    if not issue_is_open(uid):
        raise HTTPException(status_code=409, detail="Cannot unsubscribe from a closed issue.")

    #Changing STUDENT_FILE:
    with open(STUDENT_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for student in data:
            if(student.get("roll") == roll):
                if(uid not in student["subscribed_to"]):
                    return("User is not subscribed")
                student["subscribed_to"].remove(uid)
                break
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)

    #Changing ISSUES_FILE:
    with open(ISSUES_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for issue in data:
            if(issue.get("uid")==uid):
                if roll in issue["subs"]:
                    issue["subs"].remove(roll)
                break
        file.seek(0)
        file.truncate()
        json.dump(data,file,indent=2)

    return(f"Successfully unsubscribed {roll} from issue {uid}!")

#--------VOTE/UNVOTE ON A SOLUTION----------#
""" Users can vote only on comments with the "solution" key's value as `True` """
@app.patch("/vote/{roll_no}/{issue_uid}/{comment_uid}",status_code=200, description="Vote on a solution comment",tags=["student"])
def vote(roll_no:str,issue_uid:int, comment_uid:int):
    if(not(student_exists(roll_no))):
        raise HTTPException(status_code=404,detail="User does not exist")
    if is_banned(roll_no):
        raise HTTPException(status_code=403, detail="You are banned and cannot vote.")
    if(not(issue_exists(issue_uid))):
        raise HTTPException(status_code=404,detail="Issue Does not exist")

    if not issue_is_open(issue_uid):
        raise HTTPException(status_code=409, detail="Cannot vote on a closed issue.")
    if not os.path.exists(COMMENTS_FILE):
        with open(COMMENTS_FILE, "w", encoding="utf-8") as file:
            json.dump(initial_comment, file, indent=2)

    with open(COMMENTS_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for comment in data:
            if(issue_uid == comment.get("uid") and comment_uid == comment.get("comment_no")):
                if(comment.get("solution") == False):
                    raise HTTPException(status_code=422, detail="Cannot vote on a non-solution comment!")
                if(roll_no in comment["votes"]):
                    return "User Already Voted!"
                comment["votes"].append(roll_no)
                file.seek(0)
                file.truncate()
                json.dump(data,file,indent=2)
                return "Successfully Voted!"

    raise HTTPException(status_code=404, detail="Comment Does not Exist")

@app.patch("/unvote/{roll_no}/{issue_uid}/{comment_uid}",status_code=200, description="Unvote a solution comment",tags=["student"])
def unvote(roll_no:str,issue_uid:int, comment_uid:int):
    if is_banned(roll_no):
        raise HTTPException(status_code=403, detail="You are banned and cannot vote.")
    if(not(student_exists(roll_no))):
        raise HTTPException(status_code=404,detail="User does not exist")
    if(not(issue_exists(issue_uid))):
        raise HTTPException(status_code=404,detail="Issue Does not exist")
    if not issue_is_open(issue_uid):
        raise HTTPException(status_code=409, detail="Cannot vote on a closed issue.")
    
    if not os.path.exists(COMMENTS_FILE):
        with open(COMMENTS_FILE, "w", encoding="utf-8") as file:
            json.dump(initial_comment, file, indent=2)

    with open(COMMENTS_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for comment in data:
            if(issue_uid == comment.get("uid") and comment_uid == comment.get("comment_no")):
                if(comment.get("solution") == False):
                    raise HTTPException(status_code=422, detail="Cannot unvote on a non-solution comment!")
                if(not(roll_no in comment["votes"])):
                    return "User not voted at all!"
                comment["votes"].remove(roll_no)
                file.seek(0)
                file.truncate()
                json.dump(data,file,indent=2)
                return "Successfully unvoted!"

    raise HTTPException(status_code=404, detail="Comment Does not Exist")

#--------VIEW ISSUES-------#
@app.get("/view_issues", status_code=200, description="view all issues",tags=["student"])
def view_issues():
    issue_exists(0)  # Creates the issues file if it does not exist already
    with open(ISSUES_FILE, "r", encoding="utf-8") as file:
        issues = json.load(file)

    return [
        {
            "uid": issue["uid"],
            "author": issue["author"],
            "title": issue["title"],
            "status": issue["status"],
            "tags": issue.get("tags", []),
            "subs_count": len(issue["subs"])
        }
        for issue in issues
    ]

@app.get("/view_issues/{uid}",status_code=200, description="view particular issues",tags=["student"])
def view_issues_2(uid:int) -> dict:
    if issue_exists(uid):
        with open(ISSUES_FILE, "r", encoding="utf-8") as file:
            issues = json.load(file)
            for issue in issues:
                if(issue["uid"] == uid):
                    return {"uid": issue["uid"],"author": issue["author"],"title": issue["title"],"body": issue["body"],"status": issue["status"],"tags": issue.get("tags", []),"subs_count": len(issue["subs"])} 
    raise HTTPException(status_code=404,detail="ISSUE NOT FOUND")

#--------VIEW COMMENTS UNDER AN ISSUE--------#
@app.get("/view_comments/{uid}", status_code=200,tags=["student"])
def view_comments(uid: int):
    if not issue_exists(uid):
        raise HTTPException(status_code=404, detail="Issue Not Found.")

    if not os.path.exists(COMMENTS_FILE):
        with open(COMMENTS_FILE, "w", encoding="utf-8") as file:
            json.dump(initial_comment, file, indent=2)

    with open(COMMENTS_FILE, "r", encoding="utf-8") as file:
        comments = json.load(file)

    result = []
    for c in comments:
        if c["uid"] == uid:
            entry = {
                "comment_no": c["comment_no"],
                "roll": c["roll"],
                "body": c["body"],
                "solution": c["solution"],
            }
            if c["solution"]:
                entry["votes_count"] = len(c["votes"])
            result.append(entry)

    return result

#--------ADMIN PERMISSIONS--------#

#-------POST COMMENT OR SOLUTION TO AN EXISITING ISSUE--------#
class Admin_Comment_Post(BaseModel):
    roll: str = Field(description="Enter Admin Roll No.",default="EXT001")
    uid: int = Field(description="UID of issue you want to comment on",examples=[0])
    solution: bool = Field(default=False,description="Is your comment a solution to this problem?",examples=[False])
    body: str = Field(min_length=5,description="Enter your comment here")

@app.post("/admin/post_comment",description="Posting a comment or solution to the issue",status_code=201,tags=["admin"])
def admin_post_comment(comment:Admin_Comment_Post):
    if(validate_user(comment.roll) == "student"):
        raise HTTPException(status_code=403, detail="User is not admin")
    if(validate_user(comment.roll) == ""):
        raise HTTPException(status_code=404, detail = "User does not exist")
    if not issue_exists(comment.uid):
        raise HTTPException(status_code=404, detail="Issue Not Found.")
    if not issue_is_open(comment.uid):
        raise HTTPException(status_code=409, detail="Cannot comment on a closed issue. Please open issue to comment here.")

    new_comment = {"roll": comment.roll, "uid": comment.uid, "body": comment.body,"solution": comment.solution, "comment_no": new_comment_id(comment.uid), "votes":[]}

    with open(COMMENTS_FILE, "r+", encoding="utf-8") as file:
        data = json.load(file)
        data.append(new_comment)
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)
    return new_comment

#---------CREATE A NEW USER-------#
class User_Create(BaseModel):
    calling_user_roll : str = Field(description="Enter your roll number",default="000")
    roll : str = Field(description="Enter the roll number",default="IC2026006")
    role : Literal["Admin", "Student"]
    name : str = Field(description="Enter name of user(only required for admin)",default="Jason")
    password: str = Field(min_length=4, default="password123")

@app.post("/create_user",description="Create a new student or admin",status_code=201,tags=["admin"])
def create_user(user:User_Create):
    if(validate_user(user.calling_user_roll) == "student"):
        raise HTTPException(status_code=403, detail="User is not admin")
    if(validate_user(user.calling_user_roll) == ""):
        raise HTTPException(status_code=404, detail = "User does not exist")

    # Roll validation
    if user.role == "Student" and len(user.roll) != 9:
        raise HTTPException(status_code=422, detail="Student roll must be exactly 9 characters")
    if user.role == "Admin" and not user.roll.strip():
        raise HTTPException(status_code=422, detail="Roll cannot be empty")

    # Duplicate check across BOTH roles
    if admin_exists(user.roll) or student_exists(user.roll):
        raise HTTPException(status_code=409, detail="Roll number already exists")

    ensure_auth_file()
    salt_hex, pw_hash = hash_password(user.password)
    with open(AUTH_FILE, "r+", encoding="utf-8") as file:
        auth_data = json.load(file)
        auth_data.append({
            "roll_hash": hash_roll(user.roll),
            "salt": salt_hex,
            "password_hash": pw_hash,
        })
        file.seek(0)
        file.truncate()
        json.dump(auth_data, file, indent=2)

    if user.role == "Student":
        with open(STUDENT_FILE,"r+",encoding="utf-8") as file:
            data = json.load(file)
            data.append({"roll":user.roll,"banned":False,"subscribed_to":[]})
            file.seek(0)
            file.truncate()
            json.dump(data,file,indent=2)
        return {"created": user.roll, "role": "Student"}

    with open(ADMIN_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        data.append({"roll":user.roll,"name":user.name,"subscribed_to":[]})
        file.seek(0)
        file.truncate()
        json.dump(data,file,indent=2)
    return {"created": user.roll, "role": "Admin"}

#-------DELETE AN ISSUE BY ITS UID--------#
@app.delete("/delete_issue/{issue_uid}",description="Delete an exisiting issue, with all its comments",status_code=204,tags=["admin"])
def delete_issue(roll:str,issue_uid : int):
    if(validate_user(roll) == "student"):
        raise HTTPException(status_code=403, detail="User is not admin")
    if(validate_user(roll) == ""):
        raise HTTPException(status_code=404, detail = "User does not exist")
    if(not issue_exists(issue_uid)):
        raise HTTPException(status_code=404, detail="Issue does not exist")

    #IF COMMENTS FILE DOES NOT EXIST
    if not os.path.exists(COMMENTS_FILE):
        with open(COMMENTS_FILE, "w", encoding="utf-8") as file:
            json.dump(initial_comment, file, indent=2)

    #IF STUDENTS FILE DOES NOT EXIST
    if not os.path.exists(STUDENT_FILE):
        with open(STUDENT_FILE, "w", encoding="utf-8") as file:
            json.dump(intial_students, file, indent=2)
    
    with open(COMMENTS_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        data_new = [c for c in data if c.get("uid") != issue_uid]
        file.seek(0)
        file.truncate()
        json.dump(data_new,file,indent=2)

    with open(STUDENT_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for student in data:
            if issue_uid in student["subscribed_to"]:
                student["subscribed_to"].remove(issue_uid)
        file.seek(0)
        file.truncate()
        json.dump(data,file,indent=2)

    #NO NEED FOR CHECKING ADMIN_FILE EXISITENCE BECAUSE calling validate_user() calls admin_exists() which creates the ADMIN_FILE
    with open(ADMIN_FILE,"r+",encoding="utf-8") as file:
            data = json.load(file)
            for admin in data:
                if issue_uid in admin["subscribed_to"]:
                    admin["subscribed_to"].remove(issue_uid)
            file.seek(0)
            file.truncate()
            json.dump(data,file,indent=2)

    #NO NEED FOR CHECKING ISSUES_FILE EXISITENCE BECAUSE calling issue_exists() creates ISSUES_FILE
    with open(ISSUES_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        data_new = [c for c in data if c.get("uid") != issue_uid]
        file.seek(0)
        file.truncate()
        json.dump(data_new,file,indent=2)

#-------CLOSE / REOPEN AN ISSUE--------#
@app.patch("/set_issue_status/{issue_uid}", description="Close or reopen an issue", status_code=200, tags=["admin"])
def set_issue_status(roll: str, issue_uid: int, status: Literal["open", "closed"]):
    if(validate_user(roll) == "student"):
            raise HTTPException(status_code=403, detail="User is not admin")
    if(validate_user(roll) == ""):
            raise HTTPException(status_code=404, detail = "User does not exist")
    if(not issue_exists(issue_uid)):
            raise HTTPException(status_code=404, detail="Issue does not exist")

    with open(ISSUES_FILE, "r+", encoding="utf-8") as file:
        data = json.load(file)
        for issue in data:
            if issue["uid"] == issue_uid:
                if issue["status"] == status:
                    return f"Issue {issue_uid} is already {status}"
                issue["status"] = status
                break
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)

    return f"Issue {issue_uid} is now {status}"

#-------BAN / UNBAN A STUDENT--------#
@app.patch("/set_ban/{student_roll}", description="Ban or unban a student", status_code=200, tags=["admin"])
def set_ban(roll: str, student_roll: str, banned: bool):
    if(validate_user(roll) == "student"):
            raise HTTPException(status_code=403, detail="User is not admin")
    if(validate_user(roll) == ""):
            raise HTTPException(status_code=404, detail = "User does not exist")

    if not student_exists(student_roll):
        raise HTTPException(status_code=404, detail="Student not found")

    with open(STUDENT_FILE, "r+", encoding="utf-8") as file:
        data = json.load(file)
        for student in data:
            if student["roll"] == student_roll:
                if student["banned"] == banned:
                    return f"{student_roll} is already {'banned' if banned else 'unbanned'}"
                student["banned"] = banned
                break
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)

    return f"{student_roll} is now {'banned' if banned else 'unbanned'}"

#---------SUBSCRIBE / UNSUBSCRIBE TO THE ISSUE---------#
"""When the admin subscribes/unsubscribes, we change the ADMIN_FILE and the ISSUES_FILE"""
@app.patch("/admin/subscribe",description="Subscribe to an issue",status_code=200,tags=["admin"])
def admin_subscribe(roll:str, uid:int):
    if(validate_user(roll) == "student"):
        raise HTTPException(status_code=403, detail="User is not admin")
    if(validate_user(roll) == ""):
        raise HTTPException(status_code=404, detail = "User does not exist")
    if(not issue_exists(uid)):
        raise HTTPException(status_code=404, detail="Issue does not exist")

    #Changing ADMIN_FILE:
    with open(ADMIN_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for admin in data:
            if(admin.get("roll") == roll):
                if(uid in admin["subscribed_to"]):
                    return("user already subscribed")
                admin["subscribed_to"].append(uid)
                break
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)

    #Changing ISSUES_FILE:
    with open(ISSUES_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for issue in data:
            if(issue.get("uid")==uid):
                if roll not in issue["subs"]:
                    issue["subs"].append(roll)
                break
        file.seek(0)
        file.truncate()
        json.dump(data,file,indent=2)

    return(f"Successfully subscribed {roll} to issue {uid}!")

@app.patch("/admin/unsubscribe",description="Unsubscribe from an issue",status_code=200,tags=["admin"])
def admin_unsubscribe(roll:str, uid:int):
    if(validate_user(roll) == "student"):
        raise HTTPException(status_code=403, detail="User is not admin")
    if(validate_user(roll) == ""):
        raise HTTPException(status_code=404, detail = "User does not exist")
    if(not issue_exists(uid)):
        raise HTTPException(status_code=404, detail="Issue does not exist")

    #Changing ADMIN_FILE:
    with open(ADMIN_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for admin in data:
            if(admin.get("roll") == roll):
                if(uid not in admin["subscribed_to"]):
                    return("User is not subscribed")
                admin["subscribed_to"].remove(uid)
                break
        file.seek(0)
        file.truncate()
        json.dump(data, file, indent=2)

    #Changing ISSUES_FILE:
    with open(ISSUES_FILE,"r+",encoding="utf-8") as file:
        data = json.load(file)
        for issue in data:
            if(issue.get("uid")==uid):
                if roll in issue["subs"]:
                    issue["subs"].remove(roll)
                break
        file.seek(0)
        file.truncate()
        json.dump(data,file,indent=2)

    return(f"Successfully unsubscribed {roll} from issue {uid}!")
    
#--------VIEW ISSUES-------#
@app.get("/admin/view_issues", status_code=200, description="view all issues",tags=["admin"])
def admin_view_issues():
    issue_exists(0)  # Creates the issues file if it does not exist already
    with open(ISSUES_FILE, "r", encoding="utf-8") as file:
        issues = json.load(file)

    return [
        {
            "uid": issue["uid"],
            "author": issue["author"],
            "title": issue["title"],
            "status": issue["status"],
            "tags": issue.get("tags", []),
            "subs_count": len(issue["subs"])
        }
        for issue in issues
    ]

@app.get("/admin/view_issues/{uid}",status_code=200, description="view particular issues",tags=["admin"])
def admin_view_issues_2(uid:int) -> dict:
    if issue_exists(uid):
        with open(ISSUES_FILE, "r", encoding="utf-8") as file:
            issues = json.load(file)
            for issue in issues:
                if(issue["uid"] == uid):
                    return {"uid": issue["uid"],"author": issue["author"],"title": issue["title"],"body": issue["body"],"status": issue["status"],"tags": issue.get("tags", []),"subs_count": len(issue["subs"])} 
    raise HTTPException(status_code=404,detail="ISSUE NOT FOUND")

#--------VIEW COMMENTS UNDER AN ISSUE--------#
@app.get("/admin/view_comments/{uid}", status_code=200,tags=["admin"])
def admin_view_comments(uid: int):
    if not issue_exists(uid):
        raise HTTPException(status_code=404, detail="Issue Not Found.")

    if not os.path.exists(COMMENTS_FILE):
        with open(COMMENTS_FILE, "w", encoding="utf-8") as file:
            json.dump(initial_comment, file, indent=2)

    with open(COMMENTS_FILE, "r", encoding="utf-8") as file:
        comments = json.load(file)

    result = []
    for c in comments:
        if c["uid"] == uid:
            entry = {
                "comment_no": c["comment_no"],
                "roll": c["roll"],
                "body": c["body"],
                "solution": c["solution"],
            }
            if c["solution"]:
                entry["votes_count"] = len(c["votes"])
            result.append(entry)

    return result
