import os
import json
import json5
import re
import logging
from openai import OpenAI
from dotenv import load_dotenv
from langdetect import detect

# === Khởi tạo ===
load_dotenv()
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    logger.error("❌ Không tìm thấy biến môi trường OPENAI_API_KEY!")

client = OpenAI(api_key=OPENAI_API_KEY)

# === Xử lý JSON GPT trả về ===
def extract_valid_json(text: str) -> dict:
    # Xoá markdown block ```json
    text = re.sub(r"^```json\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text.strip())

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    try:
        return json5.loads(text)
    except Exception:
        pass

    json_pattern = r"\{[\s\S]+?\}"
    match = re.search(json_pattern, text)
    if match:
        json_text = match.group()
        try:
            return json.loads(json_text)
        except Exception:
            try:
                return json5.loads(json_text)
            except:
                pass

    logger.error(f"❌ GPT trả về không phải JSON hợp lệ:\n{text}")
    return {
        "root": "Không tạo được sơ đồ",
        "children": [{"text": "GPT trả về sai định dạng JSON"}]
    }

# === Tạo sơ đồ tư duy từ văn bản ===
def create_mindmap_from_text(text: str) -> dict:
    # Phát hiện ngôn ngữ
    try:
        lang = detect(text)
    except Exception:
        lang = "vi"

    if len(text.strip()) < 100:
        # Tránh gửi prompt nếu văn bản quá ngắn
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": "Nội dung không đủ chi tiết để tạo sơ đồ như yêu cầu."}]
        }

    if lang == "en":
        prompt = f"""
Please read the following content and convert it into a multi-level mindmap in JSON format.

Rules:
- Only return valid JSON.
- DO NOT guess if the content lacks details.
- If the content is too vague or abstract, return:
{{
  "root": "Cannot generate mindmap",
  "children": [{{ "text": "Content is not detailed enough to generate a mindmap." }}]
}}

Format:
{{
  "root": "Main Topic",
  "children": [
    {{
      "text": "Main Idea",
      "children": [
        {{ "text": "Sub Idea 1" }},
        {{ "text": "Sub Idea 2" }}
      ]
    }}
  ]
}}

Content to process:
{text}
""".strip()
    else:
        prompt = f"""
Bạn hãy đọc nội dung sau và tạo sơ đồ tư duy DẠNG ĐA CẤP theo mẫu JSON chuẩn dưới đây.

Yêu cầu:
- Chỉ trả về JSON hợp lệ.
- Không tự suy diễn nếu nội dung không đủ chi tiết.
- Nếu nội dung quá ngắn, trừu tượng, hoặc không rõ ràng thì trả về:
{{
  "root": "Không tạo được sơ đồ",
  "children": [{{ "text": "Nội dung không đủ chi tiết để tạo sơ đồ như yêu cầu." }}]
}}

Mẫu JSON:
{{
  "root": "Chủ đề chính",
  "children": [
    {{
      "text": "Ý chính 1",
      "children": [
        {{
          "text": "Ý phụ 1.1",
          "children": [
            {{
              "text": "Ý sâu 1.1.1",
              "children": [{{ "text": "Ý sâu hơn 1.1.1.1" }}]
            }}
          ]
        }}
      ]
    }},
    {{
      "text": "Ý chính 2",
      "children": [{{ "text": "Ý phụ 2.1" }}]
    }}
  ]
}}

Nội dung cần xử lý:
{text}
""".strip()

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Bạn là trợ lý tạo sơ đồ tư duy AI thông minh và chính xác."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1200,
            temperature=0.3
        )

        content = response.choices[0].message.content.strip()
        return extract_valid_json(content)

    except Exception as e:
        logger.error(f"❌ Lỗi khi gọi OpenAI API: {e}")
        return {
            "root": "Không tạo được sơ đồ",
            "children": [{"text": "Lỗi khi gọi OpenAI hoặc lỗi không xác định"}]
        }
