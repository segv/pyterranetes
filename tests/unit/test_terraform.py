import pytest
import shutil
import tempfile
from copy import deepcopy
from pathlib import Path
from pprint import pprint, pformat  # noqa: F401
import io
import os
import json
import re


import p10s.terraform as tf


def test_init():
    c = tf.Context()
    assert c.data == {}


def test_variable1():
    c = tf.Context()
    c += tf.Variable('foo')
    assert {'variable': {'foo': {}}} == c.data


def test_variable2():
    c = tf.Context()
    c += tf.Variable('foo', dict(
        type='string'
    ))
    assert {'variable': {'foo': {'type': 'string'}}} == c.data


def test_add():
    a = tf.Context()
    assert {} == a.data
    b = a + tf.Variable('foo', {'type': 'string'})
    assert {} == a.data
    assert {'variable': {'foo': {'type': 'string'}}} == b.data


def test_iadd():
    a = tf.Context()
    assert {} == a.data
    a += tf.Variable('foo', {'type': 'string'})
    assert {'variable': {'foo': {'type': 'string'}}} == a.data


def test_multiple_variables():
    c = tf.Context()
    c += tf.Variable('foo', dict(
        type='string'
    ))
    c += tf.Variable('bar', dict(
        default='whatever'
    ))
    assert {'variable': {'foo': {'type': 'string'},
                         'bar': {'default': 'whatever'}}} == c.data


def test_module():
    c = tf.Context()
    c += tf.Module('foo1', {
        'source': '../../module/',
        'list_of_things': [1, 2, 3]
    })
    assert {'module': {'foo1': {'source': '../../module/',
                                'list_of_things': [1, 2, 3]}}} == c.data


def test_resource():
    c = tf.Context()
    c += tf.Resource("type", "name", dict(
        var='value'
    ))
    assert {'resource': {'type': {'name': {'var': 'value'}}}} == c.data


def test_update1():
    r = tf.Resource(type="t", name="n", body=dict(
    ))
    r.update(dict(
        type="other",
        name="nother"
    ))

    assert {'resource': {'t': {'n': {'type': 'other', 'name': 'nother'}}}} == r.data


def test_hcl_as_object():
    c1 = tf.Context()
    c1 += tf.many_from_hcl("""
    terraform {
      foo = "bar"
    }

    resource "type" "name" {
      whatever {
        here = "there"
      }
    }

    """)
    c2 = tf.Context()
    c2 += tf.Terraform({'foo': 'bar'})
    c2 += tf.Resource('type', 'name', {
        'whatever': {
            'here': 'there'
        }
    })
    assert c1.data == c2.data


def test_single_hcl_raises():
    with pytest.raises(Exception):
        tf.from_hcl("""
            terraform {
              foo = "bar"
            }

            resource "type" "name" {
              whatever {
                here = "there"
              }
            }
        """)


def test_many_from_hcl_unknown_key():
    with pytest.raises(tf.HCLUnknownBlockError):
        tf.many_from_hcl("""key { }""")


def test_many_from_hcl_no_data():
    with pytest.raises(tf.HCLParseError):
        tf.many_from_hcl(""" """)


def test_from_hcl_no_data():
    with pytest.raises(tf.HCLParseError):
        tf.from_hcl(""" """)


def test_from_hcl_no_data2():
    try:
        tf.from_hcl(""" """)
    except tf.HCLParseError as e:
        assert str(e).startswith("Unable to parse")
    else:
        pytest.fail("from_hcl did not raise an exception")


def test_single_parse():
    c1 = tf.Context()
    c1 += tf.many_from_hcl("""
        terraform {
          foo = "bar"
        }
    """)
    c2 = tf.Context()
    c2 += tf.Terraform({'foo': 'bar'})
    assert c1.data == c2.data


def test_many_from_hcl_order():
    c = tf.Context()
    many = tf.many_from_hcl("""
    variable "" {
      default = "1"
    }

    variable "a" {
      default = "1"
    }

    variable "a/b" {
      default = "1"
    }

    variable "a/b/c" {
      default = "1"
    }

    """)
    assert [tf.Variable(name="", body={'default': '1'}),
            tf.Variable(name="a", body={'default': '1'}),
            tf.Variable(name="a/b", body={'default': '1'}),
            tf.Variable(name="a/b/c", body={'default': '1'}),]  == many


def test_hcl_as_data():
    c1 = tf.Context()
    c1 += tf.many_from_hcl("""
    terraform {
      foo = "bar"
    }

    resource "type" "name" {
      whatever {
        here = "there"
      }
    }

    """)
    assert {'terraform': {'foo': 'bar'},
            'resource': {
                'type': {
                    'name': {
                        'whatever': {
                            'here': 'there'
                        }
                    }
                }
            }} == c1.data


def test_hcl_heredoc():
    c = tf.Context()
    c += tf.many_from_hcl("""
        resource "foo" "bar" {
data1 = <<HEREDOC
   this is a test
HEREDOC
data2 = "this is not a test"
}
""")
    assert {'resource':
            {'foo': {
                'bar': {'data1': '   this is a test',
                        'data2': 'this is not a test'}}}} == c.data


def test_hcl_nested_named_block():
    c = tf.Context()
    c += tf.many_from_hcl("""
terraform {
  backend "foo" {
    foo = "bar"
    bar = ["baz"]

    map = {
      a = "b"
    }
  }
}
""")
    assert {
        'terraform': {
            'backend': {
                'foo': {
                    'foo': 'bar',
                    'bar': ['baz'],
                    'map': {
                        'a': 'b'
                    }
                }
            }
        }
    } == c.data


def test_modify_resource():
    resource = tf.Resource("foo", "bar", {
        "count": 7
    })
    assert resource.body['count'] == 7
    assert resource.type == 'foo'
    assert resource.name == 'bar'
    resource.body['count'] = 0
    resource.name = 'name'
    resource.type = 'type'
    assert resource.body['count'] == 0
    assert resource.name == 'name'
    assert resource.type == 'type'


def test_modify_module():
    module = tf.Module("foo", {
        "count": 7
    })

    module.name = "other"
    module.body['count'] = 0

    assert {'module': {'other': {'count': 0}}} == module.data


def test_share_resource():
    t = tf.Variable("var1", dict(default=1))
    c = tf.Context()

    c += t
    t.name = 'var2'
    c += t

    assert c.data == {'variable': {'var2': {'default': 1}}}


def test_copy_resource():
    t = tf.Variable("var1", dict(default=1))
    c = tf.Context()

    c += deepcopy(t)
    t.name = 'var2'
    c += t

    assert c.data == {'variable': {'var1': {'default': 1},
                                   'var2': {'default': 1}}}


def _terraform_as_pytest_id(v):
    if isinstance(v, tf.TerraformBlock):
        return v.short_repr()


@pytest.mark.parametrize("context_class", [tf.Context, tf.HCLContext])
@pytest.mark.parametrize("a,b", [
    (tf.Variable("var", dict(default=1)),     tf.Variable("var", dict(other=42))),
    (tf.Module("mod", dict(default=1)),       tf.Module("mod", dict(other=42))),
    (tf.Resource("type", "res", dict(val=1)), tf.Resource("type", "res", dict(val=2))),
    (tf.Data("type", "data", dict(val=1)),    tf.Data("type", "data", dict(val=2))),
    (tf.Terraform(dict(var1=1)),              tf.Terraform(dict(var2=2)))],
                         ids=_terraform_as_pytest_id)
def test_duplicate_terraform_block(context_class, a, b):
    c = context_class(strict=True)
    c += a
    with pytest.raises(tf.DuplicateBlockError):
        c += b


@pytest.mark.parametrize("context_class", [tf.Context, tf.HCLContext])
@pytest.mark.parametrize("a,b", [
    (tf.Variable("var", dict(default=1)),     tf.Variable("var2", dict(default=1))),
    (tf.Module("mod", dict(default=1)),       tf.Variable("mod", dict(default=1))),
    (tf.Resource("res1", "res", dict(val=1)), tf.Resource("res2", "res", dict(val=2))),
    (tf.Data("type1", "data", dict(val=1)),   tf.Data("type2", "data", dict(val=2))),
    (tf.Data("type", "data1", dict(val=1)),   tf.Data("type", "data2", dict(val=2)))],
                         ids=_terraform_as_pytest_id)
def test_different_terraform_block(context_class, a, b):
    c = context_class(strict=True)
    c += a
    c += b


def test_output1():
    o = tf.Output(name='foo')
    assert o.data == {'output': {'foo': {}}}


def test_output2():
    o = tf.Output(name='foo', body='bar')
    assert o.data == {'output': {'foo': 'bar'}}


def test_output3():
    o = tf.Output(aws_whatever="${var.other_thing}")
    assert o.data == {'output': {'aws_whatever': {'value': "${var.other_thing}"}}}


def test_output4():
    with pytest.raises(Exception):
        tf.Output(a='b', c='d')


def test_module_name():
    m = tf.from_hcl("""module "X" { var = "value" }""")
    m.name = "X"
    assert {'module': {'X': {'var': 'value'}}} == m.data


def test_create_output_dir(fixtures_dir):
    output_dir = fixtures_dir / 'generator_data' / 'simple' / 'does_not_exist'
    output_file = output_dir / 'output.tf.json'
    shutil.rmtree(str(output_dir), ignore_errors=True)
    c = tf.Context(output=output_file)
    c += tf.Terraform(dict(foo=42))
    c.render()

    assert output_file.exists()


def test_variables():
    c = tf.Context()
    c += tf.variables(
        foo=42,
        bar='whatever'
    )
    assert {'variable': {'foo': {'default': 42},
                         'bar': {'default': 'whatever'}}} == c.data


def test_outputs():
    c = tf.Context()
    c += tf.outputs(
        a='b',
        c='${var.c}')
    assert {'output': {'a': {'value': 'b'},
                       'c': {'value': '${var.c}'}}} == c.data


def _obj_as_pytest_id(obj):
    return json.dumps(obj)


@pytest.mark.parametrize("body",
                         [{},
                          {"value": 2},
                          {"a": {"b": "3"}},
                          {"list": []},
                          {"list": [1]},
                          {"list": [1, 2, "#"]},
                          {"list": [{}]},
                          {"list": [{"a": "2"}, 2]}],
                         ids=_obj_as_pytest_id)
@pytest.mark.parametrize("block",
                         [tf.Terraform(), tf.Variable("var"), tf.Resource("t", "n")],
                         ids=_terraform_as_pytest_id)
def test_render_as_hcl(body, block):
    out = io.StringIO()
    block = deepcopy(block)
    block.body = body
    block.render_as_hcl(out)
    out = out.getvalue()
    try:
        assert tf.from_hcl(out) == block
    except Exception as e:
        print(pformat(block), "->", pformat(out))
        raise(e)


@pytest.mark.parametrize("block, expected", [
    (tf.Terraform(body={'var': 'val'}), """terraform {
var = "val"
}
"""),
])
def test_hcl_context_add_block(fixtures_dir, block, expected):
    c = tf.HCLContext()
    c += block

    output = io.StringIO()
    c.render_to_io(output)
    assert output.getvalue() == expected


def _find_hcl_input_files():
    files = []
    hcl_context_data = Path(__file__).parent.parent / 'fixtures' / 'hcl_context_data'

    for maybe in [str(p) for p in hcl_context_data.glob("*_in.hcl")]:
        expected = Path(re.sub(r"_in[.]hcl$", "_out.hcl", maybe))
        if expected.exists():
            files.append((Path(os.path.relpath(maybe, str(hcl_context_data))),
                          Path(os.path.relpath(str(expected), str(hcl_context_data)))))
    return files


def _find_hcl_input_files_ids(path):
    return str(path)


@pytest.mark.parametrize("input_path, expected_path",
                         _find_hcl_input_files(),
                         ids=_find_hcl_input_files_ids)
def test_hcl_context_round_trip(fixtures_dir, input_path, expected_path):
    input_path = fixtures_dir / 'hcl_context_data' / input_path
    expected_path = fixtures_dir / 'hcl_context_data' / expected_path
    try:
        output = tempfile.NamedTemporaryFile(delete=False)
        c = tf.HCLContext(output=output.name)
        c += tf.many_from_hcl(input_path)

        c.render()

        expected = expected_path.open().read()
        actual = open(output.name).read()
        try:
            assert actual == expected
        except Exception as e:
            print("Generated:")
            pprint(actual)
            print("Expected:")
            pprint(expected)
            raise e
    finally:
        Path(output.name).unlink()


def test_which_terraform():
    c = tf.HCLContext()
    assert c.terraform_exists()


def test_which_terraform_no_path():
    c = tf.HCLContext()
    path = os.environ['PATH']
    os.environ['PATH'] = ""
    try:
        assert c.terraform_exists() is False
    finally:
        os.environ['PATH'] = path
