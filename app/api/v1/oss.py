import alibabacloud_oss_v2 as oss
from fastapi import APIRouter
from datetime import timedelta
import os
from dotenv import load_dotenv

# 强制清除系统环境变量,避免优先级冲突
os.environ.pop("OSS_ACCESS_KEY_ID", None)
os.environ.pop("OSS_ACCESS_KEY_SECRET", None)

load_dotenv()
router = APIRouter()

# 显式从.env文件读取凭证
access_key_id = os.getenv("OSS_ACCESS_KEY_ID")
access_key_secret = os.getenv("OSS_ACCESS_KEY_SECRET")
OSS_BUCKET = os.getenv("OSS_BUCKET")

# 调试输出:验证读取的凭证(只显示前6位)
print(f" OSS AccessKey ID: {access_key_id[:6] if access_key_id else 'None'}****")
print(f"📦 OSS Bucket: {OSS_BUCKET}")

if not access_key_id or not access_key_secret:
    raise ValueError(" OSS_ACCESS_KEY_ID 和 OSS_ACCESS_KEY_SECRET 必须在 .env 文件中配置")

# 使用静态凭证提供者,明确指定AK/SK,避免环境变量冲突
credentials_provider = oss.credentials.StaticCredentialsProvider(
    access_key_id=access_key_id,
    access_key_secret=access_key_secret
)

# 加载SDK的默认配置，并设置凭证提供者
cfg = oss.config.load_default()
cfg.credentials_provider = credentials_provider

# 方式一：只填写Region（推荐）
# 必须指定Region ID，SDK会根据Region自动构造HTTPS访问域名
cfg.region = 'cn-beijing'

# 使用配置好的信息创建OSS客户端
client = oss.Client(cfg)

# OSS 域名配置
OSS_ENDPOINT = os.getenv("OSS_ENDPOINT", "oss-cn-beijing.aliyuncs.com")


@router.get("/oss/presign")
def chat_endpoint(filename: str):
    # 根据文件扩展名判断 Content-Type
    content_type_map = {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "gif": "image/gif",
        "webp": "image/webp",
    }
    ext = filename.split(".")[-1].lower() if "." in filename else "jpg"
    content_type = content_type_map.get(ext, "application/octet-stream")

    pre_result = client.presign(oss.PutObjectRequest(
        bucket=OSS_BUCKET,
        key=filename,
        content_type=content_type,
    ), expires=timedelta(seconds=3600))

    # 返回上传 URL 和可访问的图片路径
    return {
        "uploadUrl": pre_result.url.strip('"'),
        "contentType": content_type,
        "accessUrl": f"https://{OSS_BUCKET}.{OSS_ENDPOINT}/{filename}"
    }
