# Free Fire UID to Name Check API

This version has been converted from a Like API into a UID-to-name checker.

## Endpoint

- `/` or `/check`

## Example

- `/?uid=2582545159&server_name=BD`
- `/check?uid=2582545159&server_name=BD`

## Example Output

```json
{
  "status": true,
  "data": {
    "username": "PT COACH",
    "uid": "2582545159",
    "region": "BD",
    "developer": "@DeveloperSketvia01 (Tg)"
  }
}
```

## Notes

- `tokens.json` must contain at least one valid token.
- If `server_name` is not passed, the app tries to detect it from the first token.
- Current request headers still use `ReleaseVersion: OB52` because that is how the original project was configured.
