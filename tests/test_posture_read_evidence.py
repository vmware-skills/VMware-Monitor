from vmware_monitor.ops.patching import _software_fields, patch_evidence


def test_nested_retained_but_not_active_process_proof():
    source = {
        "status": "SUCCESS",
        "base_image": {"version": "9.1"},
        "components": {"kernel": {"version": "new"}},
    }
    fields = _software_fields(source)
    assert fields["base_image"] == source["base_image"]
    assert fields["components"] == source["components"]
    assert patch_evidence(source)["status"] == "unknown"


def test_partial_depth_and_size_still_visible():
    assert _software_fields({"components": list(range(101))})["components"][-1] == {
        "_omitted_entries": 1
    }
    assert patch_evidence(None)["status"] == "unknown"
