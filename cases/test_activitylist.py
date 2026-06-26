import pytest

from jsonschema import validate
from utils.request_util import host, Request
from utils.yaml_util import read_yaml, write_yaml

@pytest.mark.order(2)
class TestActivitydetail:
    url = host +"/activity/find-list"
    schema = {
      "type": "object",
      "required": ["code","msg","data"],
        "additionalProperties": False,
        "properties": {
        "code": {
          "type": "integer"
        },
        "msg": {
          "type": "string"
        },
        "data": {
          "type": "object",
            "minItems": 1,
          "additionalProperties": False,
          "required": ["records","total"],
          "properties": {
              "records": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["activityId","activityName","description","valid"],
                    "properties": {
                        "activityId": {"type": "integer"},
                        "activityName": {"type": "string"},
                        "description": {"type": "string"},
                        "valid": {"type": "boolean"}
                        }
                }
              },
              "total": {"type": "integer"}
        }
      }
    }
    }

    # 未登录的状态下请求列表页--401
    def test_list_noLogin(self):
        r = Request().get(url=self.url,  params={"currentPage": 1, "pageSize": 10})
        assert r.status_code == 401

    # 请求列表页——登录的场景下
    def test_list_login(self):
        token = read_yaml("data.yaml", "user_token")
        header = {
            "user_token": token
        }
        r = Request().get(url=self.url, headers=header, params={"currentPage": 1, "pageSize": 10})
        # jsonSchema校验
        validate(instance=r.json(), schema=self.schema)
        # 关键字段值的校验
        assert r.json()['code'] == 200

        # 提取有效的活动id存储在yaml文件中
        activityId = {
            "activityId": r.json()['data']['records'][0]["activityId"]
        }
        write_yaml("data.yaml", activityId)

