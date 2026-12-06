# GOOGLE INTEGRATION - CENTURION

import hashlib
from datetime import datetime, timezone

GOOGLE_ID = os.environ.get('GOOGLE_CLIENT_ID', '')
GOOGLE_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET', '')

GOOGLE_CALLBACK = (
    'https://centurion-ai.onrender.com/oauth/google/callback'
)

GOOGLE_SCOPES = (
    'https://www.googleapis.com/auth/calendar.readonly '
    'https://www.googleapis.com/auth/gmail.readonly'
)

google_credentials = {}
google_states = {}
google_lock = threading.RLock()


def google_request(url, data=None, token=None):
    headers = {'Accept': 'application/json'}

    if token:
        headers['Authorization'] = 'Bearer ' + token

    if data is not None:
        data = urllib.parse.urlencode(data).encode()
        headers['Content-Type'] = (
            'application/x-www-form-urlencoded'
        )

    req = urllib.request.Request(
        url, data=data, headers=headers
    )

    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def google_token():
    with google_lock:
        if google_credentials.get('expires', 0) > time.time() + 60:
            return google_credentials['access_token']

        refresh = google_credentials.get('refresh_token')

        if not refresh:
            raise RuntimeError('Google nicht verbunden')

        result = google_request(
            'https://oauth2.googleapis.com/token',
            {
                'client_id': GOOGLE_ID,
                'client_secret': GOOGLE_SECRET,
                'refresh_token': refresh,
                'grant_type': 'refresh_token'
            }
        )

        google_credentials.update(result)
        google_credentials['expires'] = (
            time.time() + int(result.get('expires_in', 3600))
        )

        return google_credentials['access_token']


def google_calendar():
    params = urllib.parse.urlencode({
        'timeMin': datetime.now(timezone.utc).isoformat(),
        'maxResults': 20,
        'singleEvents': 'true',
        'orderBy': 'startTime'
    })

    return google_request(
        'https://www.googleapis.com/calendar/v3/'
        'calendars/primary/events?' + params,
        token=google_token()
    )


def google_mail():
    token = google_token()

    result = google_request(
        'https://gmail.googleapis.com/gmail/v1/'
        'users/me/messages?q=is%3Aunread&maxResults=10',
        token=token
    )

    mails = []

    for item in result.get('messages', []):
        message = google_request(
            'https://gmail.googleapis.com/gmail/v1/'
            'users/me/messages/' + item['id'] +
            '?format=metadata',
            token=token
        )

        headers = {
            h['name'].lower(): h['value']
            for h in message.get('payload', {}).get('headers', [])
        }

        mails.append({
            'id': item['id'],
            'from': headers.get('from', ''),
            'subject': headers.get('subject', ''),
            'date': headers.get('date', ''),
            'snippet': message.get('snippet', '')
        })

    return mails


original_get = Handler.do_GET
original_log = Handler.log_request


def secure_log(self, code='-', size='-'):
    if self.route().startswith('/oauth/'):
        return

    return original_log(self, code, size)


def google_get(self):
    path = self.route()

    routes = (
        '/oauth/google/start',
        '/oauth/google/callback',
        '/api/google/status',
        '/api/google/calendar',
        '/api/google/mail'
    )

    if path not in routes:
        return original_get(self)

    if not self.auth():
        return

    if path == '/oauth/google/start':
        if not GOOGLE_ID or not GOOGLE_SECRET:
            return self.send(503, {
                'error': 'Google-Zugangsdaten fehlen'
            })

        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)

        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode()).digest()
        ).decode().rstrip('=')

        with google_lock:
            for old in list(google_states):
                if google_states[old][0] < time.time():
                    del google_states[old]

            google_states[state] = (
                time.time() + 600, verifier
            )

        params = urllib.parse.urlencode({
            'client_id': GOOGLE_ID,
            'redirect_uri': GOOGLE_CALLBACK,
            'response_type': 'code',
            'scope': GOOGLE_SCOPES,
            'access_type': 'offline',
            'prompt': 'consent',
            'state': state,
            'code_challenge': challenge,
            'code_challenge_method': 'S256'
        })

        self.send_response(303)
        self.send_header(
            'Location',
            'https://accounts.google.com/o/oauth2/v2/auth?' + params
        )
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', '0')
        self.end_headers()
        return

    if path == '/oauth/google/callback':
        q = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query
        )

        with google_lock:
            saved = google_states.pop(
                q.get('state', [''])[0], None
            )

        if not saved or saved[0] < time.time() or not q.get('code'):
            return self.send(400, {
                'error': 'Anmeldung abgelaufen oder abgebrochen'
            })

        try:
            result = google_request(
                'https://oauth2.googleapis.com/token',
                {
                    'code': q['code'][0],
                    'client_id': GOOGLE_ID,
                    'client_secret': GOOGLE_SECRET,
                    'redirect_uri': GOOGLE_CALLBACK,
                    'grant_type': 'authorization_code',
                    'code_verifier': saved[1]
                }
            )

            with google_lock:
                google_credentials.clear()
                google_credentials.update(result)
                google_credentials['expires'] = (
                    time.time() +
                    int(result.get('expires_in', 3600))
                )

            return self.send(200, {
                'connected': True,
                'message': 'CENTURION mit Google verbunden'
            })

        except Exception:
            return self.send(502, {
                'error': 'Google-Anmeldung fehlgeschlagen'
            })

    if path == '/api/google/status':
        return self.send(200, {
            'configured': bool(GOOGLE_ID and GOOGLE_SECRET),
            'connected': bool(
                google_credentials.get('refresh_token')
                or google_credentials.get('expires', 0) > time.time()
            )
        })

    try:
        if path == '/api/google/calendar':
            return self.send(200, {
                'data': google_calendar()
            })

        if path == '/api/google/mail':
            return self.send(200, {
                'data': google_mail()
            })

    except Exception:
        return self.send(502, {
            'error': 'Google-Verbindung pruefen'
        })


Handler.do_GET = google_get
Handler.log_request = secure_log
