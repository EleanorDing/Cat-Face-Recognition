import os
import json
from sparkai.llm.llm import ChatSparkLLM
from sparkai.core.messages import ChatMessage


def generate_summary_and_radar(comments):
    """生成总评和雷达图数据"""
    prompt = f"""
    根据以下猫咪评论生成分析结果：
    {chr(10).join(comments)}

    要求：
    1. 用10个字以内总结特征
    2. 按5个维度评分（0-10分）：外貌、性格、活跃度、亲和力、特别之处
    示例JSON：
    {{
        "summary": "高冷优雅",
        "radar": {{
            "外貌": 9,
            "性格": 7,
            "活跃度": 5,
            "亲和力": 6,
            "特别之处": 8
        }}
    }}
    """

    spark = ChatSparkLLM(
        spark_api_url='wss://spark-api.xf-yun.com/v1.1/chat',
        spark_app_id='528a5484',
        spark_api_key='40ec2e7c37626bc3467e5b57b37fb9b3',
        spark_api_secret='M2I2NDYyZmQ1YWQ5ZGJmZGVkMGJjZWZl',
        spark_llm_domain='lite',
    )
    response = spark.generate([[
        ChatMessage(role="user", content=prompt)
    ]])
    result = json.loads(response.generations[0][0].text.strip('`json'))
    return result['summary'], result['radar']