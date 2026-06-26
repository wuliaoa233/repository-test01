import pytest

from jsonschema import validate
from utils.request_util import host, Request
from utils.yaml_util import read_yaml


class TestDetail:
    url = host +"/winning-records/show"
    schema = {
    "type": "object",
    "required": ["code","data","msg"],
    "additionalProperties": False,
    "properties": {
        "code": {
            "type": "integer"
        },
        "data": {
            "type": "array",
            "additionalProperties": False,
            "required": ["prizeName","prizeTier","winnerId","winnerName","winningTime"],
            "items": {
                "type": "object",
                "properties": {
                    "prizeName": {
                        "type": "string"
                    },
                    "prizeTier": {
                        "type": "string"
                    },
                    "winnerId": {
                        "type": "integer"
                    },
                    "winnerName": {
                        "type": "string"
                    },
                    "winningTime": {
                        "type": "string"
                    }
                }
            }
        },
        "msg": {
            "type": "string"
        }
    }
}

    @pytest.mark.parametrize("id", [{"activityId": "24"},])
    #未登录状态下查询中奖记录
    def test_detail_noLogin(self,id):
        data = {
            "activityId": id["activityId"]
        }
        r = Request().get(url=self.url, params=data)
        assert r.status_code == 401

    # id存在
    @pytest.mark.parametrize("id", [{"activityId": "24"}])
    #登录状态下查询中奖记录
    def test_detail_login_suc(self,id):
        data = {
            "activityId": id["activityId"]
        }
        token = read_yaml("data.yaml", "user_token")
        header = {
            "user_token": token
        }
        r = Request().post(url=self.url, json=data, headers=header)

        #jsonSchema校验
        validate(instance=r.json(),schema=self.schema)
        #assert关键字段值的校验
        assert r.json()["code"] == 200

    @pytest.mark.parametrize("id", [
        # id不存在
        {
            "activityId": "-1"
        },
    ])

    # id不存在
    def test_detail_login_nosuchid(self, id):
        data = {
            "activityId": id["activityId"]
        }
        token = read_yaml("data.yaml", "user_token")
        header = {
            "user_token": token
        }
        r = Request().post(url=self.url, json=data, headers=header)

        validate(instance=r.json(), schema=self.schema)
        assert r.json()["code"] == 200
        assert r.json()["data"] == []

    @pytest.mark.parametrize("id", [
        # 传入错误格式的id
        {
            "activityId": "a",
            "msg": "JSON parse error: Unrecognized token 'a': was expecting (JSON String, Number, Array, Object or token 'null', 'true' or 'false')"
        }
    ])
    # id格式错误
    def test_detail_login_idwrong(self, id):
        data = {
            "activityId": id["activityId"]
        }
        token = read_yaml("data.yaml", "user_token")
        header = {
            "user_token": token
        }
        r = Request().post(url=self.url, json=data, headers=header)

        assert r.json()["code"] == 500


    # #博客详情页——blogId错误
    # @pytest.mark.parametrize("blogId",["",1234,"比特",-100,999999999999999999999999999999999999])
    # def test_detail_fail(self,blogId):
    #     url = self.url
    #     #配置参数
    #     params = {
    #         "blogId":blogId
    #     }
    #
    #     token = read_yaml("data.yml", "user_token_header")
    #     header = {
    #         "user_token_header": token
    #     }
    #     r = Request().get(url=url, headers=header)
    #
    #     expect_json = {
    #         "code": "FAIL",
    #         "errMsg": "内部错误, 请联系管理员",
    #         "data": None
    #     }
    #
    #     assert r.json() == expect_json


