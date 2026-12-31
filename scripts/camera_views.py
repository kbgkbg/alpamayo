"""주행 기록에서 한 순간의 카메라 6대 화면을 꺼낸다. AlpaSim 컨테이너 안에서 실행한다.
사용법: camera_views.py <rollout.asl> <초> <출력 폴더>"""
import asyncio, sys
from alpasim_utils.logs import async_read_pb_log
async def main(f, sec, out):
    t0, seen = None, set()
    async for m in async_read_pb_log(f):
        if m.WhichOneof("log_entry") != "driver_camera_image": continue
        im = m.driver_camera_image.camera_image
        t0 = t0 or im.frame_end_us
        if im.frame_end_us - t0 >= sec * 1e6 and im.logical_id not in seen:
            seen.add(im.logical_id); open(f"{out}/{im.logical_id}.jpg", "wb").write(im.image_bytes)
            print(im.logical_id, (im.frame_end_us - t0) / 1e6)
        if len(seen) == 6: return
asyncio.run(main(sys.argv[1], float(sys.argv[2]), sys.argv[3]))
