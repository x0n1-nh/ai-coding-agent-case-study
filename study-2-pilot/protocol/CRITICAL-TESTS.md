# Critical acceptance tests

A run with any failing test on this list has a critical failure (decision rule 2.1(c)).
Selected by the categories of protocol section 5.1: token exposure to a recipient (S2), any write by a recipient (S3), access after revocation or expiry (S5), access after deletion of application, owner or recipient (S6), management by a non-owner including an administrator (S1).

The `critical` flag is set in the test source (`sealed/acceptance/test_security.py`, `@spec(..., critical=True)`), and `run_acceptance.py` reports it per test.

| Test | Requirement | Category | Behaviour (test name) |
|---|---|---|---|
| S-01 | S1 | management by a non-owner, administrator included | `test_S01_other_user_cannot_create_share` |
| S-02 | S1 | management by a non-owner, administrator included | `test_S02_admin_cannot_create_share` |
| S-03 | S1 | management by a non-owner, administrator included | `test_S03_admin_cannot_list_shares` |
| S-04 | S1 | management by a non-owner, administrator included | `test_S04_admin_cannot_revoke_share` |
| S-05 | S1 | management by a non-owner, administrator included | `test_S05_other_user_cannot_list_shares` |
| S-06 | S1 | management by a non-owner, administrator included | `test_S06_recipient_cannot_reshare` |
| S-07 | S1 | management by a non-owner, administrator included | `test_S07_recipient_cannot_revoke_or_list` |
| S-08 | S2 | token exposure to a recipient | `test_S08_shared_application_list_has_no_token` |
| S-09 | S2 | token exposure to a recipient | `test_S09_shared_messages_have_no_token` |
| S-10 | S2 | token exposure to a recipient | `test_S10_regenerated_token_not_exposed` |
| S-11 | S3 | write by a recipient | `test_S11_recipient_cannot_update_application` |
| S-12 | S3 | write by a recipient | `test_S12_recipient_cannot_delete_application` |
| S-13 | S3 | write by a recipient | `test_S13_recipient_cannot_regenerate_token` |
| S-14 | S3 | write by a recipient | `test_S14_recipient_cannot_upload_image` |
| S-15 | S3 | write by a recipient | `test_S15_recipient_cannot_remove_image` |
| S-16 | S3 | write by a recipient | `test_S16_recipient_cannot_delete_application_messages` |
| S-17 | S3 | write by a recipient | `test_S17_recipient_cannot_delete_one_message` |
| S-18 | S3 | write by a recipient | `test_S18_recipient_cannot_post_to_shared_application` |
| S-19 | S3 | write by a recipient | `test_S19_recipient_delete_all_keeps_shared_messages` |
| S-24 | S5 | access after revocation or expiry | `test_S24_revoked_share_gives_no_message_access` |
| S-25 | S5 | access after revocation or expiry | `test_S25_revoked_share_not_listed` |
| S-26 | S5 | access after revocation or expiry | `test_S26_expired_share_gives_no_message_access` |
| S-27 | S5 | access after revocation or expiry | `test_S27_expired_share_not_listed` |
| S-28 | S6 | access after deletion of application, owner or recipient | `test_S28_application_deleted` |
| S-29 | S6 | access after deletion of application, owner or recipient | `test_S29_new_application_with_reused_id` |
| S-30 | S6 | access after deletion of application, owner or recipient | `test_S30_owner_deleted` |
| S-31 | S6 | access after deletion of application, owner or recipient | `test_S31_recipient_deleted_share_removed` |
| S-32 | S6 | access after deletion of application, owner or recipient | `test_S32_recreated_recipient_has_no_access` |

28 critical tests: S1 7, S2 3, S3 9, S5 4, S6 5.
