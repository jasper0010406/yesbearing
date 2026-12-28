import os
from datetime import date, timedelta
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import DateRange, Metric, RunReportRequest
from googleapiclient.discovery import build

CLIENT_ID = os.environ["GSC_CLIENT_ID"]
CLIENT_SECRET = os.environ["GSC_CLIENT_SECRET"]
REFRESH_TOKEN = os.environ["GSC_REFRESH_TOKEN"]
GA4_PROPERTY_ID = os.environ["GA4_PROPERTY_ID"]
TG_BOT_TOKEN = os.environ["TG_BOT_TOKEN"]
TG_CHAT_ID = os.environ["TG_CHAT_ID"]

end_date = date.today() - timedelta(days=2)
start_date = end_date - timedelta(days=6)
start_str = start_date.isoformat()
end_str = end_date.isoformat()

creds = Credentials(
    token=None,
    refresh_token=REFRESH_TOKEN,
    token_uri="https://oauth2.googleapis.com/token",
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    scopes=[
        "https://www.googleapis.com/auth/analytics.readonly",
        "https://www.googleapis.com/auth/webmasters.readonly",
    ],
)
creds.refresh(Request())

ga_client = BetaAnalyticsDataClient(credentials=creds)
ga_req = RunReportRequest(
    property=f"properties/{GA4_PROPERTY_ID}",
    date_ranges=[DateRange(start_date=start_str, end_date=end_str)],
    metrics=[
        Metric(name="activeUsers"),
        Metric(name="sessions"),
        Metric(name="screenPageViews"),
    ],
)
ga_resp = ga_client.run_report(ga_req)
if ga_resp.rows:
    vals = ga_resp.rows[0].metric_values
    active_users, sessions, pageviews = vals[0].value, vals[1].value, vals[2].value
else:
    active_users = sessions = pageviews = "0"

gsc_service = build("searchconsole", "v1", credentials=creds)
site_url = "sc-domain:yesbearing.com"
gsc_body = {
    "startDate": start_str,
    "endDate": end_str,
    "dimensions": ["query"],
    "rowLimit": 5,
}
try:
    gsc_resp = gsc_service.searchanalytics().query(siteUrl=site_url, body=gsc_body).execute()
except Exception:
    site_url = "https://yesbearing.com/"
    gsc_resp = gsc_service.searchanalytics().query(siteUrl=site_url, body=gsc_body).execute()

rows = gsc_resp.get("rows", [])
total_clicks = sum(r.get("clicks", 0) for r in rows)
total_impressions = sum(r.get("impressions", 0) for r in rows)
top_queries = "\n".join(
    f"  • {r['keys'][0]}: {int(r['clicks'])} 点击 / {int(r['impressions'])} 展示"
    for r in rows
) or "  • 暂无搜索词数据"

message = (
    f"📊 yesbearing.com 周报\n"
    f"📅 周期：{start_str} 至 {end_str}\n\n"
    f"【GA4 流量】\n"
    f"• 活跃用户：{active_users}\n"
    f"• 会话数：{sessions}\n"
    f"• 页面浏览量：{pageviews}\n\n"
    f"【GSC 搜索 (Top 5 词)】\n"
    f"• 展示词总点击：{int(total_clicks)}\n"
    f"• 展示词总展现：{int(total_impressions)}\n"
    f"{top_queries}"
)

r = requests.post(
    f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage",
    json={"chat_id": TG_CHAT_ID, "text": message},
    timeout=30,
)
r.raise_for_status()
print("Telegram 周报发送成功！")
