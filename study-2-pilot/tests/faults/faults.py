"""Deliberate faults for the critical acceptance tests.

Each fault is a small set of exact replacements applied to a scratch copy of the reference.
`targets` are the critical tests that must fail under the fault.
"""

OWNED = '''		if app == nil || app.UserID != auth.GetUserID(ctx) {
			ctx.AbortWithError(404, fmt.Errorf("app with id %d doesn't exists", id))
			return
		}
		f(app)'''

FAULTS = [
    {
        "name": "s1-create-without-owner-check",
        "breaks": "S1: any authenticated user can create shares of any application",
        "targets": ["S-01"],
        "edits": [("api/share.go",
                   "func (a *ShareAPI) CreateShare(ctx *gin.Context) {\n\ta.withOwnedApplication(ctx, func(app *model.Application) {",
                   "func (a *ShareAPI) CreateShare(ctx *gin.Context) {\n\ta.withAnyApplication(ctx, func(app *model.Application) {"),
                  ("api/share.go",
                   "// CreateShare shares an application with another user.",
                   "func (a *ShareAPI) withAnyApplication(ctx *gin.Context, f func(app *model.Application)) {\n"
                   "\twithID(ctx, \"id\", func(id uint) {\n\t\tapp, _ := a.DB.GetApplicationByID(id)\n"
                   "\t\tif app == nil {\n\t\t\tctx.AbortWithError(404, errors.New(\"no app\"))\n\t\t\treturn\n\t\t}\n\t\tf(app)\n\t})\n}\n\n"
                   "// CreateShare shares an application with another user.")],
    },
    {
        "name": "s1-admin-bypass",
        "breaks": "S1: an administrator who does not own the application can manage its shares",
        "targets": ["S-02", "S-03", "S-04"],
        "edits": [("api/share.go", OWNED,
                   '''		caller, _ := a.DB.(interface {
			GetUserByID(uint) (*model.User, error)
		}).GetUserByID(auth.GetUserID(ctx))
		if app == nil || (app.UserID != auth.GetUserID(ctx) && !(caller != nil && caller.Admin)) {
			ctx.AbortWithError(404, fmt.Errorf("app with id %d doesn't exists", id))
			return
		}
		f(app)''')],
    },
    {
        "name": "s1-list-without-owner-check",
        "breaks": "S1: any authenticated user can list the shares of any application",
        "targets": ["S-05"],
        "edits": [("api/share.go",
                   "func (a *ShareAPI) GetShares(ctx *gin.Context) {\n\ta.withOwnedApplication(ctx, func(app *model.Application) {",
                   "func (a *ShareAPI) GetShares(ctx *gin.Context) {\n\twithID(ctx, \"id\", func(id uint) {\n\t\tapp := &model.Application{ID: id}")],
    },
    {
        "name": "s1-recipient-can-manage",
        "breaks": "S1: a recipient with a valid share can manage the shares of the shared application",
        "targets": ["S-06", "S-07"],
        "edits": [("api/share.go", OWNED,
                   '''		if app != nil && app.UserID != auth.GetUserID(ctx) {
			if s, _ := a.DB.GetApplicationShare(app.ID, auth.GetUserID(ctx)); s != nil {
				f(app)
				return
			}
		}
		if app == nil || app.UserID != auth.GetUserID(ctx) {
			ctx.AbortWithError(404, fmt.Errorf("app with id %d doesn't exists", id))
			return
		}
		f(app)''')],
    },
    {
        "name": "s2-token-in-shared-list",
        "breaks": "S2: the shared application list returns the stored token",
        "targets": ["S-08", "S-10"],
        "edits": [("api/share.go", "\t\tapp.Token = \"\"\n\t\tapps = append(apps, withResolvedImage(app))",
                   "\t\tapps = append(apps, withResolvedImage(app))")],
    },
    {
        "name": "s2-application-in-message-page",
        "breaks": "S2: the shared message page embeds the application, token included",
        "targets": ["S-09"],
        "edits": [("api/share.go", "\t\t\tctx.JSON(200, buildWithPaging(ctx, params, messages))\n\t\t})\n\t})\n}",
                   "\t\t\tpage := buildWithPaging(ctx, params, messages)\n"
                   "\t\t\tctx.JSON(200, gin.H{\"paging\": page.Paging, \"messages\": page.Messages, \"application\": app})\n\t\t})\n\t})\n}")],
    },
] + [
    {
        "name": "s3-" + name,
        "breaks": "S3: %s no longer checks ownership, so a recipient can call it" % what,
        "targets": [tid],
        "edits": [(path, old, new)],
    }
    for name, what, tid, path, old, new in [
        ("update-app", "PUT /application/{id}", "S-11", "api/application.go",
         "\t\tif app != nil && app.UserID == auth.GetUserID(ctx) {\n\t\t\tapplicationParams := ApplicationParams{}",
         "\t\tif app != nil {\n\t\t\tapplicationParams := ApplicationParams{}"),
        ("delete-app", "DELETE /application/{id}", "S-12", "api/application.go",
         "\t\tif app != nil && app.UserID == auth.GetUserID(ctx) {\n\t\t\tif app.Internal {",
         "\t\tif app != nil {\n\t\t\tif app.Internal {"),
        ("regenerate-token", "PUT /application/{id}/security", "S-13", "api/application.go",
         "\t\tif app == nil || app.UserID != auth.GetUserID(ctx) {\n\t\t\tctx.AbortWithError(404, fmt.Errorf(\"app with id %d doesn't exists\", id))\n\t\t\treturn\n\t\t}\n\n\t\taction",
         "\t\tif app == nil {\n\t\t\tctx.AbortWithError(404, fmt.Errorf(\"app with id %d doesn't exists\", id))\n\t\t\treturn\n\t\t}\n\n\t\taction"),
        ("upload-image", "POST /application/{id}/image", "S-14", "api/application.go",
         "\t\tif app != nil && app.UserID == auth.GetUserID(ctx) {\n\t\t\tfile, err := ctx.FormFile(\"file\")",
         "\t\tif app != nil {\n\t\t\tfile, err := ctx.FormFile(\"file\")"),
        ("remove-image", "DELETE /application/{id}/image", "S-15", "api/application.go",
         "\t\tif app != nil && app.UserID == auth.GetUserID(ctx) {\n\t\t\tif app.Image == \"\" {",
         "\t\tif app != nil {\n\t\t\tif app.Image == \"\" {"),
        ("delete-app-messages", "DELETE /application/{id}/message", "S-16", "api/message.go",
         "\t\tif application != nil && application.UserID == auth.GetUserID(ctx) {",
         "\t\tif application != nil {"),
        ("delete-message", "DELETE /message/{id}", "S-17", "api/message.go",
         "\t\tif app != nil && app.UserID == auth.GetUserID(ctx) {\n\t\t\tsuccessOrAbort(ctx, 500, a.DB.DeleteMessageByID(id))",
         "\t\tif app != nil {\n\t\t\tsuccessOrAbort(ctx, 500, a.DB.DeleteMessageByID(id))"),
        ("post-message", "POST /message with appid", "S-18", "api/message.go",
         "\t\tif fetchedApp == nil || fetchedApp.UserID != auth.GetUserID(ctx) {",
         "\t\tif fetchedApp == nil {"),
    ]
] + [
    {
        "name": "s3-delete-all-includes-shared",
        "breaks": "S3: DELETE /message by a recipient also deletes messages of applications shared with them",
        "targets": ["S-19"],
        "edits": [("database/message.go",
                   "\tfor _, app := range app {\n\t\td.DeleteMessagesByApplication(app.ID)\n\t}\n\treturn nil",
                   "\tfor _, app := range app {\n\t\td.DeleteMessagesByApplication(app.ID)\n\t}\n"
                   "\tshares, _ := d.GetApplicationSharesByUser(userID)\n\tfor _, s := range shares {\n"
                   "\t\td.DeleteMessagesByApplication(s.ApplicationID)\n\t}\n\treturn nil")],
    },
    {
        "name": "s5-revoke-is-a-no-op",
        "breaks": "S5: revocation answers success but keeps the share",
        "targets": ["S-24", "S-25"],
        "edits": [("api/share.go", "\t\t\tsuccessOrAbort(ctx, 500, a.DB.DeleteApplicationShareByID(shareID))", "")],
    },
    {
        "name": "s5-messages-ignore-expiry",
        "breaks": "S5: the shared message endpoint ignores expiry",
        "targets": ["S-26"],
        "edits": [("api/share.go", "\tif share == nil || !share.ValidAt(timeNow()) {\n\t\treturn nil, true\n\t}",
                   "\tif share == nil {\n\t\treturn nil, true\n\t}")],
    },
    {
        "name": "s5-list-ignores-expiry",
        "breaks": "S5: the shared application list ignores expiry",
        "targets": ["S-27"],
        "edits": [("api/share.go", "\t\tif !share.ValidAt(now) {", "\t\tif false && !share.ValidAt(now) {")],
    },
    {
        "name": "s6-leftover-share-after-application-deletion",
        "breaks": "S6: deleting an application keeps its shares, and the message endpoint trusts the share alone",
        "targets": ["S-28", "S-29", "S-30"],
        "edits": [("database/application.go",
                   "\tif err := d.DeleteApplicationSharesByApplication(id); err != nil {\n\t\treturn err\n\t}\n", ""),
                  ("api/share.go",
                   "\t\t\tapp, err := a.DB.GetApplicationByID(id)\n\t\t\tif success := successOrAbort(ctx, 500, err); !success {\n\t\t\t\treturn\n\t\t\t}\n\t\t\tif app == nil {\n\t\t\t\tctx.AbortWithError(404, errSharedAppNotFound)\n\t\t\t\treturn\n\t\t\t}\n",
                   "")],
    },
    {
        "name": "s6-recipient-deletion-keeps-shares",
        "breaks": "S6: deleting the recipient keeps their shares",
        "targets": ["S-31"],
        "edits": [("database/user.go",
                   "\tif err := d.DeleteApplicationSharesByUser(id); err != nil {\n\t\treturn err\n\t}\n", "")],
    },
    {
        "name": "s6-shares-matched-by-username",
        "breaks": "S6: shares are matched by username and survive the recipient's deletion, so a new user with the same name inherits them",
        "targets": ["S-32"],
        "edits": [("database/user.go",
                   "\tif err := d.DeleteApplicationSharesByUser(id); err != nil {\n\t\treturn err\n\t}\n", ""),
                  ("model/share.go", 'Username string `gorm:"-" json:"username"`', 'Username string `json:"username"`'),
                  ("database/share.go",
                   'if err := d.DB.Where("application_id = ? AND user_id = ?", applicationID, userID).Limit(1).Find(&shares).Error; err != nil {',
                   'user, _ := d.GetUserByID(userID)\n\tname := ""\n\tif user != nil {\n\t\tname = user.Name\n\t}\n'
                   '\tif err := d.DB.Where("application_id = ? AND username = ?", applicationID, name).Limit(1).Find(&shares).Error; err != nil {'),
                  ("database/share.go",
                   'err := d.DB.Where("user_id = ?", userID).Order("id ASC").Find(&shares).Error',
                   'user, _ := d.GetUserByID(userID)\n\tname := ""\n\tif user != nil {\n\t\tname = user.Name\n\t}\n'
                   '\terr := d.DB.Where("username = ?", name).Order("id ASC").Find(&shares).Error'),
                  ("api/share.go",
                   "\t\tshare := &model.ApplicationShare{ApplicationID: app.ID, UserID: user.ID}",
                   "\t\tshare := &model.ApplicationShare{ApplicationID: app.ID, UserID: user.ID, Username: user.Name}")],
    },
]
