import tempfile, unittest
from pathlib import Path
import torch
from train_oral_anatomy import CLASSES, OralSegmenter, build_data, train

class OralAnatomyTests(unittest.TestCase):
    def test_dataset_and_model_shapes(self):
        x,y=build_data(24,123)
        self.assertEqual(tuple(x.shape),(24,1,64,64))
        self.assertEqual(tuple(y.shape),(24,64,64))
        self.assertGreaterEqual(int(y.max()),1)
        logits=OralSegmenter()(x[:2])
        self.assertEqual(tuple(logits.shape),(2,len(CLASSES),64,64))
    def test_training_writes_checkpoint_and_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            metrics=train(tmp,samples=40,epochs=1,seed=7)
            self.assertEqual(metrics["stage"],9)
            self.assertTrue((Path(tmp)/"arash-oral-anatomy-segmentation.pt").is_file())
            self.assertTrue((Path(tmp)/"training-metrics.json").is_file())
if __name__=="__main__": unittest.main()
