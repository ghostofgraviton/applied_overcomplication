# Dorm-Judge

Dorm-judge is a system which allows students of IIIT-B to put issues and suggest solutions to issues in their hostels in a systematic and organised manner, where each issue is assigned tags, so as to indicate what type of issues are involved in brief.

The admin(s) have the power to inspect, close delete and reopen issues.

**STUDENT**
Every Student has the option to:
1) Post *an issue*(`POST` request)
2) Post a *comment or solution to an existing issue* (`POST` request)
3) Subscribe to an issue(`PATCH` request)
4) Vote on a *solution* (`PATCH` request)
5) View issues(`GET` request)
6) View comments of an issue(`GET` request)

**ADMIN**
An admin has the option to:
1) Post a *comment or solution to an existing issue* (`POST` request)
2) Create new user(`POST` Request)
3) Delete an issue(`DELETE` request)
4) Close or Reopen an existing issue(`PATCH` request)
5) Ban or unban user(`PATCH` request)
6) Subscribe to an issue(`PATCH` request)
7) View issues(`GET` request)
8) View comments of an issue(`GET` request)