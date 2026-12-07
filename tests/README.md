# Tests

pytest suites using the Flask test client. Required checks include:

- the API rejects an invalid service token
- a regular employee can't open the admin dashboard
- a repeated event ID creates one stored record
- a delivery failure is visible
