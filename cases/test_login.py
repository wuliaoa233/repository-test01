'''
登录——接口自动化测试
'''
import re

import pytest

from jsonschema import validate

from utils.request_util import host, Request
from utils.yaml_util import write_yaml

@pytest.mark.order(1)
class TestLogin:
    url = host + "/password/login"
    # 【旧 schema — 已注释】
    # schema = {
    #   "type": "object",
    #   "required": ["code","msg","data"],
    #   "additionalProperties": False,
    #   "properties": {
    #     "code": {
    #       "type": "string"
    #     },
    #     "msg": {
    #       "type": "string"
    #     },
    #     "data": {
    #       "type": ["string","null"]
    #     }
    #   }
    # }
    #
    # 【新 schema — 适配实际返回格式】
    # 实际返回: {"code": 200, "msg": "", "data": {"identity": "ADMIN", "token": "eyJhb..."}}
    #           code=int, errMsg→msg, data=object(内含identity+token) 或 null
    schema = {
      "type": "object",
      "required": ["code", "msg", "data"],
      "additionalProperties": False,
      "properties": {
        "code": {
          "type": "integer"
        },
        "msg": {
          "type": "string"
        },
        "data": {
          "oneOf": [
            {"type": "null"},
            {
              "type": "object",
              "required": ["identity", "token"],
              "additionalProperties": False,
              "properties": {
                "identity": {"type": "string"},
                "token": {"type": "string"}
              }
            }
          ]
        }
      }
    }

    @pytest.mark.parametrize("login",[
        #错误的账号和密码
        {
            "username": "18888888890",
            "password": "123",
            "msg":"手机号或邮箱不存在，请检查",
            "mandatoryIdentity": "ADMIN"
        },
        #错误的账号，正确的密码
        {
            "username": "18888888890",
            "password": "123456",
            "msg": "手机号或邮箱不存在，请检查",
            "mandatoryIdentity": "ADMIN"
        },
        #正确的账号，错误的密码
        {
            "username": "18888888888",
            "password": "123",
            "msg":"密码错误",
            "mandatoryIdentity": "ADMIN"
        },
        #普通用户登录管理员界面
        {
            "username": "18888888888",
            "password": "123456",
            "msg": "身份错误",
            "mandatoryIdentity": "NORMAL"
        },
        #账号和密码都为空（多字段校验顺序不固定，改用子串包含检查）
        {
            "username": "",
            "password": "",
            "msg_contains": ["密码不能为空！", "手机或邮箱不能为空！"],
            "mandatoryIdentity": "ADMIN"
        },
        #过长的账号
        {
            "username": "这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号这是一个很长的账号",
            "password": "123456",
            "msg": "请输入正确格式的手机号或邮箱",
            "mandatoryIdentity": "ADMIN"
        },
        #过长的密码
        {
            "username": "18888888888",
            "password": "这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码这是一个很长的密码",
            "msg": "密码错误",
            "mandatoryIdentity": "ADMIN"
        }
    ])
    #异常登录——放在正常登录之前 ？
    def test_login_fail(self,login):
        data = {
            "loginName": login["username"],
            "password": login["password"],
            "mandatoryIdentity": login["mandatoryIdentity"],
        }
        r = Request().post(url=self.url, json=data)

        validate(instance=r.json(), schema=self.schema)


        assert r.json()["code"] != 200
        if "msg_contains" in login:
            for keyword in login["msg_contains"]:
                assert keyword in r.json()['msg'], f"期望包含 '{keyword}'，实际 msg: {r.json()['msg']}"
        else:
            assert r.json()['msg'] == login["msg"]


    #正常登录
    @pytest.mark.parametrize("login",[
        {
            "username":"18888888888",
            "password":"123456",
            "mandatoryIdentity": "ADMIN"
        },
        {
            "username": "18888888887",
            "password": "123456",
            "mandatoryIdentity": "ADMIN"
        }
    ])
    def test_login_success(self,login):
        data = {
            "loginName": login["username"],
            "password": login["password"],
            "mandatoryIdentity": login["mandatoryIdentity"],
        }
        r = Request().post(url=self.url,json=data)

        validate(instance=r.json(),schema=self.schema)


        assert r.json()["code"] == 200
        assert re.match('\S{100,}', r.json()['data']['token'])


        token = {
            "user_token": r.json()['data']['token']
        }
        write_yaml("data.yaml",token)