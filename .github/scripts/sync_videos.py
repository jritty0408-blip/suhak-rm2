"""반별 유튜브 재생목록을 읽어 홈페이지의 수업 영상 목록(videos.json)을 만든다.

GitHub Actions(.github/workflows/sync-videos.yml)가 하루 2번 실행한다.
영상 제목은 업로드한 파일 이름 모양이어야 한다: "20261224 GA2 지수함수와로그함수 3" (뒤의 "삐"는 무시)
"""
import json
import re
import sys
import urllib.request

PLAYLISTS = {  # 반: 재생목록 ID. 새 반이 생기면 한 줄 더한다.
    "GA2": "PLRGchZYwJ8Y0",
    "GC3": "PLEn0SJQuqWFQ",
    "Z": "PLGOwZ_dErrHs",
}
UNIT_NAMES = {  # 파일 이름에 띄어쓰기 없이 들어간 단원명
    "지수와로그": "지수와 로그",
    "지수함수와로그함수": "지수함수와 로그함수",
}
TITLE = re.compile(r"^(\d{4})(\d\d)(\d\d)[ _]+(Z|GA2|GC3)[ _]+(.+?)(?:[ _]+(\d{1,2}))?(?:[ _]*삐)?$")
OUTPUT = "videos.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
    "Accept-Language": "ko",
    "Cookie": "SOCS=CAI",
}


def fetch(url, body=None):
    headers = dict(HEADERS)
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=30) as r:
        return r.read().decode("utf-8")


def playlist_ids(list_id):
    """재생목록의 영상 ID. 100개가 넘으면 이어지는 쪽도 읽는다."""
    page = fetch(f"https://www.youtube.com/playlist?list={list_id}&hl=ko")
    version = re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"', page)
    ids = []
    for _ in range(30):
        ids += re.findall(r'"videoId":"([\w-]{11})"', page)
        token = re.search(r'"continuationCommand":\{"token":"([^"]+)"', page)
        if not token or not version:
            break
        page = fetch("https://www.youtube.com/youtubei/v1/browse?prettyPrint=false", {
            "context": {"client": {"clientName": "WEB", "clientVersion": version.group(1), "hl": "ko"}},
            "continuation": token.group(1),
        }).replace('": ', '":')
    return list(dict.fromkeys(ids))


def video_title(video_id):
    url = f"https://www.youtube.com/oembed?url=https://youtu.be/{video_id}&format=json"
    return json.loads(fetch(url))["title"]


def parse(title, klass, video_id):
    m = TITLE.match(title.strip())
    if not m or m[4] != klass:
        return None
    unit = UNIT_NAMES.get(m[5], m[5])
    unit = re.sub(r"[<>&\"'`\\]", "", unit)
    number = f" ({int(m[6])})" if m[6] else ""  # 번호 없는 제목(질문 영상 등)은 그대로 쓴다
    return {"c": klass, "d": f"{m[1]}-{m[2]}-{m[3]}", "t": unit + number, "yt": video_id}


def main():
    try:
        with open(OUTPUT, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = []
    known = {v["yt"]: v for v in old}
    result, failed = [], False
    for klass, list_id in PLAYLISTS.items():
        found = []
        try:
            for video_id in playlist_ids(list_id):
                try:
                    item = parse(video_title(video_id), klass, video_id)
                except Exception as e:  # 비공개·삭제 영상 또는 일시 오류
                    print(f"{klass} {video_id}: 제목을 읽지 못함 ({e})")
                    item = known.get(video_id)
                if item:
                    found.append(item)
                else:
                    print(f"{klass} {video_id}: 제목 모양이 달라 건너뜀")
        except Exception as e:
            print(f"{klass}: 재생목록을 읽지 못함 ({e})")
            found = []
        before = [v for v in old if v["c"] == klass]
        if not found and before:  # 읽기 실패로 목록이 통째로 사라지지 않게 한다
            found, failed = before, True
            print(f"{klass}: 영상이 0개라 이전 목록을 유지")
        print(f"{klass}: {len(found)}개")
        result += found
    def order(v):  # 번호 없는 영상은 같은 날 번호 영상 뒤에 둔다
        n = re.search(r"\((\d+)\)$", v["t"])
        return v["d"], v["c"], int(n[1]) if n else 100

    result.sort(key=order)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join(json.dumps(v, ensure_ascii=False) for v in result) + "\n]\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
