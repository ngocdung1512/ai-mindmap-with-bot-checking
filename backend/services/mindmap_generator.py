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
    try:
        lang = detect(text)
    except Exception:
        lang = "vi"

    # Đã bỏ chặn độ dài tối thiểu để linh hoạt hơn

    if lang == "en":
        prompt = f"""
Please convert the following content into a multi-level mindmap in valid JSON format.

Instructions:
- Only return valid JSON.
- If the content lacks detail, you may supplement it with logical and relevant ideas.
- If the content is too vague, still attempt to infer reasonable structure.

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

Content:
{text}
""".strip()
    else:
        prompt = f"""
Hãy chuyển nội dung sau thành một sơ đồ tư duy DẠNG ĐA CẤP theo định dạng JSON hợp lệ.

Yêu cầu:
- Chỉ trả về JSON hợp lệ.
- Nếu nội dung chưa đủ chi tiết, bạn có thể bổ sung thêm các ý liên quan hợp lý để hoàn thiện sơ đồ.
- Cố gắng suy luận sơ đồ phù hợp từ nội dung được cung cấp.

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

Nội dung:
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
