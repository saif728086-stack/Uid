from flask import Flask, request, jsonify
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from google.protobuf.json_format import MessageToDict
from google.protobuf.message import DecodeError
import binascii
import requests
import json
import like_count_pb2
import uid_generator_pb2
import base64
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)

DEVELOPER_NAME = "@rayhanjod (Tg)"
AES_KEY = b'Yg&tc%DEuh6%Zc^8'
AES_IV = b'6oyZDr22E3ychjM%'


def load_tokens():
    try:
        with open("tokens.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        app.logger.error(f"Error loading tokens: {e}")
        return []


def encrypt_message(plaintext: bytes):
    try:
        cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
        padded_message = pad(plaintext, AES.block_size)
        encrypted_message = cipher.encrypt(padded_message)
        return binascii.hexlify(encrypted_message).decode("utf-8")
    except Exception as e:
        app.logger.error(f"Error encrypting message: {e}")
        return None


def create_uid_protobuf(uid: str):
    try:
        message = uid_generator_pb2.uid_generator()
        message.saturn_ = int(uid)
        message.garena = 1
        return message.SerializeToString()
    except Exception as e:
        app.logger.error(f"Error creating uid protobuf: {e}")
        return None


def enc(uid: str):
    protobuf_data = create_uid_protobuf(uid)
    if protobuf_data is None:
        return None
    return encrypt_message(protobuf_data)


def detect_region_from_token(token: str):
    try:
        payload = token.split('.')[1]
        payload += '=' * (-len(payload) % 4)
        decoded_payload = base64.urlsafe_b64decode(payload).decode('utf-8')
        parsed_payload = json.loads(decoded_payload)
        return parsed_payload.get('lock_region', '').upper()
    except Exception as e:
        app.logger.error(f"Error decoding token payload: {e}")
        return ""


def get_profile_url(server_name: str):
    if server_name == "IND":
        return "https://client.ind.freefiremobile.com/GetPlayerPersonalShow"
    if server_name in {"BR", "US", "SAC", "NA"}:
        return "https://client.us.freefiremobile.com/GetPlayerPersonalShow"
    return "https://clientbp.ggpolarbear.com/GetPlayerPersonalShow"


def decode_protobuf(binary: bytes):
    try:
        items = like_count_pb2.Info()
        items.ParseFromString(binary)
        return items
    except DecodeError as e:
        app.logger.error(f"Error decoding protobuf data: {e}")
        return None
    except Exception as e:
        app.logger.error(f"Unexpected error during protobuf decoding: {e}")
        return None


def fetch_player_info(uid: str, server_name: str, token: str):
    encrypted_uid = enc(uid)
    if encrypted_uid is None:
        return None, "Encryption failed"

    url = get_profile_url(server_name)
    edata = bytes.fromhex(encrypted_uid)
    headers = {
        'User-Agent': "Dalvik/2.1.0 (Linux; U; Android 9; ASUS_Z01QD Build/PI)",
        'Connection': "Keep-Alive",
        'Accept-Encoding': "gzip",
        'Authorization': f"Bearer {token}",
        'Content-Type': "application/x-www-form-urlencoded",
        'Expect': "100-continue",
        'X-Unity-Version': "2018.4.11f1",
        'X-GA': "v1 1",
        'ReleaseVersion': "OB52"
    }

    try:
        response = requests.post(url, data=edata, headers=headers, verify=False, timeout=20)
        if response.status_code != 200:
            return None, f"Upstream returned {response.status_code}"

        decoded = decode_protobuf(response.content)
        if decoded is None:
            return None, "Unable to decode player data"

        data = MessageToDict(decoded, preserving_proto_field_name=True)
        account_info = data.get("AccountInfo", {}) or data.get("account_info", {})
        return account_info, None
    except Exception as e:
        app.logger.error(f"Error fetching player info: {e}")
        return None, str(e)


@app.route('/', methods=['GET'])
def index():
    uid = request.args.get("uid", "").strip()
    if not uid:
        return jsonify({
            "status": True,
            "data": {
                "message": "Use /?uid=123456789 or /check?uid=123456789&server_name=BD",
                "developer": DEVELOPER_NAME
            }
        })

    if not uid.isdigit():
        return jsonify({
            "status": False,
            "data": {
                "message": "Invalid UID",
                "developer": DEVELOPER_NAME
            }
        }), 400

    tokens = load_tokens()
    if not tokens:
        return jsonify({
            "status": False,
            "data": {
                "message": "tokens.json load failed or empty",
                "developer": DEVELOPER_NAME
            }
        }), 500

    token = tokens[0].get("token", "")
    server_name = request.args.get("server_name", "").strip().upper()
    if not server_name:
        server_name = detect_region_from_token(token)

    if not server_name:
        return jsonify({
            "status": False,
            "data": {
                "message": "server_name missing and token region not found",
                "developer": DEVELOPER_NAME
            }
        }), 400

    account_info, error = fetch_player_info(uid, server_name, token)
    if error:
        return jsonify({
            "status": False,
            "data": {
                "message": error,
                "developer": DEVELOPER_NAME
            }
        }), 500

    username = account_info.get("PlayerNickname") or account_info.get("player_nickname") or "Unknown"
    player_uid = account_info.get("UID") or account_info.get("uid") or uid
    region = account_info.get("Region") or account_info.get("region") or server_name

    return jsonify({
        "status": True,
        "data": {
            "username": username,
            "uid": str(player_uid),
            "region": str(region),
            "developer": DEVELOPER_NAME
        }
    })


@app.route('/check', methods=['GET'])
def check_uid():
    return index()


if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
