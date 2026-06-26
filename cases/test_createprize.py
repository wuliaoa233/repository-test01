'''
添加奖品接口
'''
import os
from pickle import FALSE

import json
import pytest
from jsonschema import validate

from utils.request_util import host, Request
from utils.yaml_util import read_yaml

photo_path = r"C:\Users\lx\Pictures\Screenshots\屏幕截图 2026-06-16 202525.png"

class TestAddprize:
    url = host + "/prize/create"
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
          "type": "integer"
        }
      }
    }

    #未登录状态下请求add接口
    def test_add_noLogin(self):
        r = Request().post(url=self.url)
        r.status_code == 401

    #测试添加博客——添加成功+添加失败
    @pytest.mark.parametrize("prize_json,photo_path,expect_success",[
        # 添加成功
        (
                {"prizeName": "API-test-automation", "description": "这是接口自动化测试", "price": 12},
                photo_path,
                True
        ),
        # 名称为空
        (
                {"prizeName": "", "description": "这是接口自动化测试", "price": 12},
                photo_path,
                False
        ),
        # 描述为空
        (
                {"prizeName": "API-test-automation", "description": "", "price": 12},
                photo_path,
                False
        ),
        # 名称+描述都为空
        (
                {"prizeName": "", "description": "", "price": 12},
                photo_path,
                False
        ),
    ])
    def test_add(self, prize_json, photo_path, expect_success):
        token = read_yaml("data.yaml","user_token")
        header = {
            "user_token":token
        }

        with open(photo_path, "rb") as f:
            files = {
                "param": (None, json.dumps(prize_json), "text/plain"),
                "prizePic": (os.path.basename(photo_path), f, "image/png")
            }
            r = Request().post(url=self.url, files=files, headers=header)

            # 验证 jsonSchema
        validate(instance=r.json(), schema=self.schema)

        if expect_success:
            # 成功：code=200, data 是数字（奖品ID）, msg 为空
            assert r.json()["code"] == 200
            assert isinstance(r.json()["data"], int)
            assert r.json()["msg"] == ""
        else:
            # 失败：code 不是 200
            assert r.json()["code"] != 200