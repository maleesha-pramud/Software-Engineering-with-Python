# Pagebound threat model (v1.0)

**What we protect:** members' loans (who reads what), members' passwords, and the shelf counts.
**Trust boundary:** everything that arrives over HTTP is untrusted, including the phone app's requests.

| STRIDE | Threat | Status in v1.0 | How (note) |
|---|---|---|---|
| **S**poofing | Log in as someone else | Fixed | scrypt hashes; one answer for "no user" and "wrong password" (46) |
| **S**poofing | Borrow as someone else | Fixed on `/v1` | the token decides the member, not the body (53) |
| **T**ampering | SQL injection | Fixed | `?` placeholders everywhere (45) |
| **T**ampering | Bad data from scripts or bugs | Fixed | NOT NULL, CHECK, foreign keys (50) |
| **T**ampering | Returning someone else's loan | **Open** | `/v1/returns` doesn't ask who you are |
| **R**epudiation | "I never borrowed that" | Partly | every loan has a member and a date; no audit log of admin actions |
| **I**nformation disclosure | Seeing someone else's loans | Fixed | 401 without a token, 403 for others (46) |
| **I**nformation disclosure | A stolen database backup | Partly | passwords are hashed; loans are still readable |
| **I**nformation disclosure | Tokens read on the network | **Open** | needs HTTPS, from a proxy in front of Pagebound |
| **D**enial of service | Huge responses | Fixed | at most 100 items per page (44) |
| **D**enial of service | Slow queries as data grows | Fixed | indexes on the busy queries (51) |
| **D**enial of service | Guessing passwords fast | **Open** | scrypt slows each guess; no rate limit yet |
| **E**levation of privilege | A member borrows for others | Fixed | only admins may set `member` (53) |

## Open risks we accept for v1.0, and when we'll fix them

1. **The old routes** (`/borrow`, `/return`, `/login`, `/search`) still trust the body, for old app versions. They go away in v2.0; the phone app has used `/v1` since v0.3.
2. **No HTTPS in Pagebound itself.** IT runs it behind their HTTPS proxy. Never expose port 8000 directly.
3. **Tokens live in memory.** A restart logs everyone out. Annoying, not dangerous.
4. **No rate limit on logins.** Next on the list.
5. **Anyone can return any loan.** Returns happen at the desk today; `/v1/returns` becomes staff-only in v1.1.
