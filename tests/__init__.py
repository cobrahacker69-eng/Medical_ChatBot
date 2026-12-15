"""Synthetic regression tests for the unvalidated symptom prototype."""


def form_client(app):
    client = app.test_client()
    if "requests" in app.extensions:
        from local_demo import Window
        app.extensions["requests"] = Window(40)
        client.get("/")
        with client.session_transaction() as session:
            token = session["csrf"]
        assert client.post("/guest", data={"csrf_token": token}).status_code == 302
        with client.session_transaction() as session:
            client.environ_base["HTTP_X_CSRF_TOKEN"] = session["csrf"]
    return client
