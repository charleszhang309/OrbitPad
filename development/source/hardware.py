import sys, time, json, hashlib, argparse, platform

VID, PID = 0x36B0, 0x3124


def ident(path):
    return hashlib.sha256(path).hexdigest()[:16]


def enum():
    import hid

    return [
        x
        for x in hid.enumerate()
        if x.get("usage_page") == 0xFF60
        and x.get("usage") == 0x61
        or (x["vendor_id"], x["product_id"]) == (VID, PID)
    ]


def select(device):
    return next(
        x
        for x in enum()
        if ident(x["path"]) == device
        and x.get("usage_page") == 0xFF60
        and x.get("usage") == 0x61
    )


def exchange(dev, p):
    p = bytes(p)
    size = {1: 1, 17: 1, 8: 3, 4: 4, 20: 4, 7: 3}[p[0]]
    if dev.write(b"\0" + p.ljust(32, b"\0")) != 33:
        raise IOError("short write")
    a = bytes(dev.read(32, 700))
    if len(a) != 32 or a[:size] != p[:size]:
        raise IOError("timeout or mismatched response " + a.hex())
    return a


def open_device(device, override=False):
    import hid

    x = select(device)
    if not override and (x["vendor_id"], x["product_id"]) != (VID, PID):
        raise ValueError("VID/PID mismatch")
    dev = hid.device()
    dev.open_path(x["path"])
    try:
        if exchange(dev, [1])[1:3] != b"\0\x0c":
            raise ValueError("unknown version")
        return dev
    except Exception:
        dev.close()
        raise


def probe(dev):
    data = {}
    for p in (
        [[1], [17]]
        + [[8, 2, i] for i in range(1, 5)]
        + [[20, l, 0, d] for l in range(4) for d in range(2)]
        + [[4, 2, 0, 4]]
    ):
        start = time.monotonic()
        a = exchange(dev, p)
        data[bytes(p).hex()] = [
            a[:6].hex(),
            round(1000 * (time.monotonic() - start), 2),
        ]
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--probe")
    p.add_argument("--mode", choices=["USB", "BLE", "2.4G"])
    p.add_argument("--other-id", action="store_true")
    a = p.parse_args()
    print(
        json.dumps(
            dict(
                os=platform.system(),
                mode=a.mode,
                interfaces=[
                    dict(
                        id=ident(x["path"]),
                        vid=x["vendor_id"],
                        pid=x["product_id"],
                        page=x.get("usage_page"),
                        usage=x.get("usage"),
                        interface=x.get("interface_number"),
                    )
                    for x in enum()
                ],
            )
        )
    )
    if a.probe:
        dev = open_device(a.probe, a.other_id)
        try:
            print(json.dumps(probe(dev)))
        finally:
            dev.close()
