import pytest

from jsonschema import validate
from utils.request_util import host, Request
from utils.yaml_util import read_yaml


class TestDetail:
    url = host +"/activity-detail/find"
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["code","data","msg"],
        "properties": {
            "code": {"type": "integer"},
            "data": {
                "type": "object",
                "additionalProperties": False,
                "required": ["activityId","activityName","description","prizes","users","valid"],
                "properties": {
                    "activityId": {"type": "integer"},
                    "activityName": {"type": "string"},
                    "description": {"type": "string"},
                    "prizes": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["description", "imageUrl", "name", "price", "prizeAmount", "prizeId","prizeTierName", "valid"],
                            "properties": {
                                "description": {"type": "string"},
                                "imageUrl": {"type": "string"},
                                "name": {"type": "string"},
                                "price": {"type": "number"},
                                "prizeAmount": {"type": "integer"},
                                "prizeId": {"type": "integer"},
                                "prizeTierName": {"type": "string"},
                                "valid": {"type": "boolean"}
                            },
                        }
                    },
                    "users": {
                        "type": "array",
                        "additionalProperties": False,
                        "required": ["userId","userName","valid"],
                        "items": {
                            "type": "object",
                            "properties": {
                                "userId": {"type": "integer"},
                                "userName": {"type": "string"},
                                "valid": {"type": "boolean"}
                            },
                        }
                    },
                    "valid": {
                        "type": "boolean"
                    }
                },
            },
            "msg": {
                "type": "string"
            }
        }
    }

    #未登录状态下查看活动详情
    def test_detail_noLogin(self):
        url = self.url + "?activityId=" + str(read_yaml("data.yaml","activityId"))
        r = Request().get(url=url)
        assert r.status_code == 200

    #登录状态下请求博客详情页
    #正常请求
    def test_detail_login(self):
        url = self.url + "?activityId=" + str(read_yaml("data.yaml", "activityId"))
        token = read_yaml("data.yaml", "user_token")
        header = {
            "user_token": token
        }
        r = Request().get(url=url,headers=header)

        #jsonSchema校验
        validate(instance=r.json(),schema=self.schema)
        #assert关键字段值的校验
        assert r.json()["code"] == 200

    #活动详情——activityId错误
    @pytest.mark.parametrize("activityId",["毛毛兔",1234,"aa",-100,999999999999999999999999999999999999])
    def test_detail_fail(self,activityId):
        url = self.url
        #配置参数
        params = {
            "activityId":activityId
        }


        r = Request().get(url=url)

        assert r.json()["code"] == 500


