"""Fresh compiled module graph contracts; no ARM evaluation."""

import unittest

from artifacts import load_artifact
from test_composition_contract import assert_composition_contract
from test_storage_security import assert_storage_security
from test_web_security import assert_web_security


class CompositionTests(unittest.TestCase):
    def test_compiled_module_graph(self):
        template = load_artifact()
        assert_composition_contract(template)
        assert_storage_security(template)
        assert_web_security(template)


if __name__ == '__main__':
    unittest.main()
