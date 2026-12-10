import modal

from exp.S1.describe import answer, jobs, load_model, save

app = modal.App("memory-room-s1-parts")
image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("torch==2.8.0", "torchvision==0.23.0", "transformers==4.57.1",
                      "pillow", "accelerate").add_local_python_source("exp.S1.describe"))


@app.cls(image=image, gpu="L40S", max_containers=1, timeout=1800)
class Describe:
    @modal.enter()
    def setup(self):
        self.model,self.proc = load_model("Qwen/Qwen3-VL-8B-Instruct", False)

    @modal.method()
    def run(self, photos, question, seed):
        return answer(self.model,self.proc,photos,question,seed)


@app.local_entrypoint()
def test():
    worker = Describe()
    for path,photos,question,seed in jobs("8b"):
        save(path,worker.run.remote(photos,question,seed))
