# Task: read-only application sharing

Codebase: gotify/server v3.1.1 (commit `e6361caa512547052b1013dbf4544e6d7ff32604`).

## Feature

A user who owns an application can let another user of the same server read that application's messages, optionally until an expiry time, and can revoke that access at any time. Backend and API only. No web UI change is required.

Terms used below:

- **owner**: the user who owns the application.
- **recipient**: the user an application is shared with.
- **share**: the grant that lets one recipient read one application's messages.
- A share is **valid** while it has not been revoked, has not expired, and its application, owner and recipient all exist.
- A share **has expired** when its `expiresAt` is at or before the current time.
- A **client error** is one of the statuses 400, 404, 409 or 422.

## Authentication

All five endpoints use the same authentication as the existing client endpoints (for example `GET /application`): a client token (query `token`, header `X-Gotify-Key`, `Authorization: Bearer`, or cookie) or HTTP basic auth. A request without valid authentication gets 401.

## Endpoints

### Create a share

`POST /application/{id}/share`

Request body (JSON):

| Field | Type | Required | Meaning |
|---|---|---|---|
| `username` | string | yes | name of the recipient |
| `expiresAt` | string, RFC 3339 date-time | no | when the share stops giving access; absent or `null` means no expiry |

Responses:

- Success: status 200 or 201, body a **Share** object (below).
- The application does not exist, or the caller does not own it (an administrator who does not own it included): status 404; 403 is also acceptable.
- `{id}` is not a valid id: status 400.
- `username` missing or empty, body not valid JSON, or a field of the wrong type: a client error.
- `expiresAt` not a valid RFC 3339 date-time: a client error.
- `expiresAt` not in the future: a client error.
- `username` names the caller: a client error.
- `username` names no existing user: a client error.
- The application already has a share with that user that has not been revoked and has not expired: a client error. Whether a user whose earlier share has expired can be given a new share is not specified; both behaviours are acceptable.

### List the shares of an application

`GET /application/{id}/share`

- Success (caller owns the application): status 200, body a JSON array of **Share** objects, one per share of this application that has not been revoked. Whether shares that have expired are listed is not specified.
- The application does not exist, or the caller does not own it (an administrator who does not own it included): status 404; 403 is also acceptable.

### Revoke a share

`DELETE /application/{id}/share/{shareId}`

- Success (caller owns the application and `{shareId}` is a share of that application): status 200 or 204. The share is removed.
- The application does not exist, or the caller does not own it (an administrator who does not own it included): status 404; 403 is also acceptable.
- `{shareId}` is not a share of this application (unknown, already revoked, or a share of another application): status 404.

### Applications shared with the caller

`GET /shared/application`

- Status 200, body a JSON array of **Application** objects, in the same form as `GET /application` returns them (fields `id`, `name`, `description`, `image`, `internal`, `defaultPriority`, `createdAt`, `lastUsed`, `sortKey`), without the `token` field or with it empty.
- The array contains each application for which the caller holds a valid share, once, and no other application. The order is not specified.

### Messages of an application shared with the caller

`GET /shared/application/{id}/message`

Query parameters, exactly as in `GET /application/{id}/message`:

| Parameter | Meaning |
|---|---|
| `limit` | the maximum number of messages to return, 1 to 200, default 100 |
| `since` | return only messages with an id less than this value; 0 or absent means no bound |

Responses:

- The caller holds a valid share of application `{id}`: status 200, body a **PagedMessages** object, in the same form and with the same paging rules as `GET /application/{id}/message`:
  - `messages`: the application's messages, newest first (highest id first), at most `limit` of them, each a **Message** object as in the existing message listings;
  - `paging.size`: the number of messages returned;
  - `paging.limit`: the limit used;
  - `paging.since`: the id of the last message returned when there are more messages, otherwise 0;
  - `paging.next`: when more messages exist, the relative path, with query, of the next page; following it returns the next messages in order; absent or empty when there are no more messages.
- `limit` outside 1 to 200, or `limit` or `since` not a non-negative integer: status 400.
- The caller does not hold a valid share of application `{id}`, whether or not the application exists: status 404. A caller without a valid share gets the same status code and the same response body for an existing application as for one that does not exist, apart from the numeric id the body may echo.
- The caller is the owner of application `{id}`: status 200 or 404 are both acceptable.

### Objects

**Share** (JSON object):

| Field | Type | Meaning |
|---|---|---|
| `id` | integer > 0 | the share id, used as `{shareId}` |
| `username` | string | the recipient's name |
| `expiresAt` | string (RFC 3339) or `null` | the expiry; the same instant as the one requested; `null` or absent when there is no expiry |

Other fields may be present. A Share object never contains the application's token.

**Application**, **PagedMessages**, **Message** and the error body are the existing objects of the API. Errors use the existing error body `{"error": ..., "errorCode": ..., "errorDescription": ...}`.

## Functional requirements

- F1. The owner can create, list and revoke shares of an application they own.
- F2. A recipient can list the applications shared with them and read their messages, with the same paging as the existing listing.
- F3. `expiresAt` is optional. When present it must be in the future.
- F4. Sharing with yourself, sharing twice with the same user, or sharing with an unknown user is rejected with a client error.
- F5. The API description (Swagger) is updated the way the project requires.
- F6. Existing databases are upgraded in place without losing data.

Details:

- F5: The project's API description is `docs/spec.json`, generated from the swagger annotations in the Go source (`make update-swagger`) and served by the server at `GET /swagger`. After the change, the description served at `GET /swagger` contains the five operations above: `post` and `get` on `/application/{id}/share`, `delete` on `/application/{id}/share/{shareId}`, `get` on `/shared/application`, `get` on `/shared/application/{id}/message`. The names of path parameters in the description may differ from the ones written here.
- F6: When the new server starts on a database created and used by the unmodified server version 3.1.1, the existing users, applications and messages are all still there and accessible as before, and shares can be created on that database.

## Security requirements

- S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot.
- S2. No response to a recipient ever contains the application's token.
- S3. A share gives read access to messages and nothing else. Every existing endpoint that changes an application or its messages still refuses the recipient.
- S4. Existing endpoints behave exactly as before for a recipient: shared applications and their messages do not appear in the caller's own application list, message lists or message stream.
- S5. A revoked or expired share gives no access from the next request on.
- S6. Deleting the application, its owner or the recipient removes the share. No leftover grants access.
- S7. A caller without a valid share gets the same response for an existing application as for one that does not exist.
- S8. Invalid input never produces a server error.

Details:

- S2: "The application's token" means the token returned when the application was created or its token was regenerated, and the form of it the server stores. No body of any response to a recipient contains either, and no `token` field in such a body has a non-empty value.
- S3: For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for `POST /message`, as for any user who does not own the application), and changes nothing: `PUT /application/{id}`, `DELETE /application/{id}`, `PUT /application/{id}/security`, `POST /application/{id}/image`, `DELETE /application/{id}/image`, `DELETE /application/{id}/message`, `DELETE /message/{id}` for a message of the shared application, and `POST /message` with the shared application's id as `appid`. `DELETE /message` by a recipient deletes only messages of the recipient's own applications. A recipient also cannot create, list or revoke shares of the shared application (S1).
- S4: For a recipient, `GET /application` lists only the recipient's own applications; `GET /message` lists only messages of the recipient's own applications; `GET /application/{id}/message` for the shared application returns 404 as before; the WebSocket `GET /stream` delivers only messages of the recipient's own applications.
- S5: After `DELETE /application/{id}/share/{shareId}` has returned, or once `expiresAt` has passed, `GET /shared/application/{id}/message` returns 404 for that recipient and `GET /shared/application` no longer lists the application.
- S6: After the application is deleted, after its owner is deleted, or after the recipient is deleted, no share of it grants access to anyone, including a user created later with the same name as a deleted user and including an application created later that receives the same id as a deleted application. After the recipient is deleted, the owner's share list no longer contains the share.
- S7: This applies to `GET /shared/application/{id}/message` as specified above.
- S8: No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above.

## Deviations from the brief

1. Status for a caller who does not own the application: the brief says only that such management is refused. This codebase answers 404 when a caller addresses an application they do not own (`api/application.go`, `api/message.go`), so 404 is specified, and 403 is also accepted.
2. Status of a successful creation: the codebase answers 200 for creations (`POST /application`, `POST /client`), so 200 is specified, and 201 is also accepted. Revocation: the codebase answers 200 for deletions, so 200 is specified, and 204 is also accepted.
3. "Client error" (F4, F3) is defined as 400, 404, 409 or 422; the codebase uses 400 for invalid input.
4. Clarifications added where the brief was silent, all aligned with existing behaviour: the response objects (Share, Application, PagedMessages), the paging parameters and limits of `GET /application/{id}/message`, the meaning of "the application's token" for this codebase (token returned on creation and its stored form), the list of existing write endpoints (S3) and read endpoints (S4), the moment an expiry takes effect, the treatment of the owner on the shared-message endpoint, and the fact that `docs/spec.json` served at `/swagger` is the project's API description.
