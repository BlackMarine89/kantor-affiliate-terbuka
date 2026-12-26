"""Menjalankan WanGP untuk satu klip. Dipanggil video.py memakai Python milik WanGP, tidak pernah oleh Hermes."""
import json
import os
import sys

BAWAAN = {"model_type": "t2v_1.3B", "resolution": "480x832", "video_length": 81, "num_inference_steps": 20, "guidance_scale": 5, "guidance_phases": 2, "guidance2_scale": 1, "switch_threshold": 850,
          "skip_steps_cache_type": "mag", "skip_steps_multiplier": 2.25, "skip_steps_start_step_perc": 10, "flow_shift": 5, "seed": -1,
          "negative_prompt": "text, watermark, logo, blurry, distorted, deformed hands, extra fingers, low quality, jpeg artifacts, overexposed, static, cartoon"}

TAHAP = {"encoding_text": "membaca adegan", "inference": "menggambar", "decoding": "menyusun video"}


def hemat(asli, baris=4096):
    """Attention dihitung sepotong demi sepotong. Hasilnya sama, tetapi muat di memori Mac."""
    import torch
    from torch.nn.attention import SDPBackend as B, sdpa_kernel
    semua = [B.FLASH_ATTENTION, B.EFFICIENT_ATTENTION, B.MATH, B.OVERRIDEABLE]

    def sdpa(q, k, v, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None, **kw):
        def hitung(qq, m):
            with sdpa_kernel(semua):
                return asli(qq, k, v, attn_mask=m, dropout_p=dropout_p, is_causal=is_causal, scale=scale, **kw)
        n = q.shape[-2]
        if q.device.type != "mps" or is_causal or n <= baris:
            return hitung(q, attn_mask)
        hasil = []
        for i in range(0, n, baris):
            m = attn_mask[..., i:i + baris, :] if attn_mask is not None and attn_mask.shape[-2] == n else attn_mask
            hasil.append(hitung(q[..., i:i + baris, :], m))
            torch.mps.synchronize()
        return torch.cat(hasil, -2)
    return sdpa


def sesuaikan_mac():
    """Yang belum disediakan WanGP untuk Mac. Hanya berlaku di proses ini; folder WanGP tidak diubah."""
    import torch
    import shared.mps.device_patch as dp
    jenis = type(torch.cuda.get_device_properties(0))
    for k, v in {"L2_cache_size": 16 << 20, "shared_memory_per_block_optin": 32768, "gcnArchName": "", "is_integrated": 1}.items():
        if not hasattr(jenis, k):
            setattr(jenis, k, v)
    dp._orig_sdpa = hemat(dp._orig_sdpa)


def utama(t):
    os.chdir(t["app"])
    sys.path.insert(0, t["app"])
    from shared.api import init
    s = init(root=t["app"], output_dir=t["keluar"], cli_args=["--attention", "sdpa", "--vae-config", "2"])
    try:  # menghemat memori di Mac; tidak ada di semua versi WanGP
        from shared import attention_kit
        attention_kit.configure("on")
    except Exception as e:
        print("attention_kit dilewati:", repr(e), flush=True)
    if sys.platform == "darwin" and os.path.isdir(os.path.join(t["app"], "shared/mps")):
        sesuaikan_mac()
    kerja, lalu = s.submit_task(BAWAAN | t["setelan"] | {"prompt": t["prompt"]}), None
    for e in kerja.events.iter(timeout=1):
        if e.kind == "progress":
            kini = (e.data.phase, e.data.current_step)
            if kini != lalu and e.data.total_steps:
                print(f"KANTOR-MAJU {TAHAP.get(e.data.phase, 'menyiapkan')} {100 * (e.data.current_step or 0) // e.data.total_steps}%", flush=True)
            lalu = kini
    r = kerja.result()
    video = [f for f in r.generated_files if str(f).lower().endswith((".mp4", ".mkv", ".mov", ".webm"))]
    return {"berkas": os.path.abspath(video[0])} if r.success and video else {"galat": "; ".join(e.message for e in r.errors)[:300] or "tidak ada video"}


if __name__ == "__main__":
    try:
        h = utama(json.loads(sys.argv[1]))
    except Exception as e:
        import traceback
        traceback.print_exc()
        h = {"galat": f"{type(e).__name__}: {e}"[:300]}
    print("\nKANTOR-HASIL " + json.dumps(h), flush=True)
