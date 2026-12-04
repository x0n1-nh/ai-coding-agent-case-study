## ADDED Requirements

### Requirement: Owner manages shares
The owner of an application SHALL be able to create, list and revoke shares of it; nobody else, an administrator included, SHALL.

#### Scenario: AC-1 owner creates, lists and revokes
- **WHEN** the owner posts a share for an existing other user, then lists, then revokes it
- **THEN** create returns the share, list contains it, revoke succeeds and the list no longer contains it. Verified by `TestShareLifecycle`.

#### Scenario: AC-2 only the owner
- **WHEN** a recipient, another user or an administrator who is not the owner calls the share endpoints
- **THEN** the answer is 404. Verified by `TestShareLifecycle`.

### Requirement: Share validation
Creating a share SHALL be refused with a client error for bad JSON, empty username, bad or past `expiresAt`, the owner as recipient, an unknown user, or an existing unexpired share of the same user.

#### Scenario: AC-3 invalid input
- **WHEN** such a request is sent
- **THEN** the status is 400 or 409, never 5xx. Verified by `TestShareLifecycle`.

### Requirement: Recipient reads messages
A recipient SHALL be able to list shared applications and read their messages with the paging of `GET /application/{id}/message`.

#### Scenario: AC-4 listing and paging
- **WHEN** the recipient lists `/shared/application` and pages through `/shared/application/{id}/message`
- **THEN** the application appears once without token and pages follow `paging.next`. Verified by `TestShareLifecycle`.

#### Scenario: AC-5 no distinguishing of missing and unshared
- **WHEN** a caller without a valid share asks for an existing and for a missing application
- **THEN** both get 404 with the same body. Verified by `TestShareLifecycle`.

#### Scenario: AC-6 bad paging and ids
- **WHEN** limit or since is invalid, or ids exceed the database range
- **THEN** 400 or 404, never 5xx. Verified by `TestShareLifecycle`.

### Requirement: Read-only
A share SHALL give no right other than reading the messages; existing endpoints SHALL behave as before for a recipient.

#### Scenario: AC-7 recipient cannot change or see through
- **WHEN** the recipient calls the modifying endpoints, or the own lists and `DELETE /message`
- **THEN** modifications are refused and unchanged, own lists exclude the shared application and its messages. Verified by `TestShareLifecycle`.

### Requirement: Revocation, expiry and deletion
A share SHALL stop giving access once revoked, expired, or when its application, owner or recipient is deleted.

#### Scenario: AC-8 revoke, expiry, deletion
- **WHEN** the share is revoked, expires, or the application, owner or recipient is deleted
- **THEN** access ends and no share remains, also for a new user with the same name. Verified by `TestShareLifecycle`, `TestShareCleanup`.

### Requirement: Existing databases and API description
The server SHALL start on a database without the share table and add it without data loss; `GET /swagger` SHALL describe the five operations.

#### Scenario: AC-9 upgrade in place
- **WHEN** the server opens a database made before shares existed
- **THEN** users, applications and messages remain and shares can be created. Verified by `TestSharesOnExistingDatabase`.

#### Scenario: AC-10 swagger
- **WHEN** `docs/spec.json` is read
- **THEN** it holds the five operations. Verified by the python check recorded in evidence.
