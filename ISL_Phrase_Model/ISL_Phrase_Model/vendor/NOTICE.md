The graph and encoder code is from AI4Bharat/OpenHands commit
`b9ccf9eaf2a71301fc4601a64a6af06fdef04c9b`.
The local encoder accepts a plain Python dictionary for graph arguments.
See LICENSE.txt and CITATION.cff in this directory.
https://github.com/AI4Bharat/OpenHands/tree/b9ccf9eaf2a71301fc4601a64a6af06fdef04c9b

The base encoder was extracted from the OpenHands checkpoints_v1 INCLUDE
ST-GCN release (epoch 215, step 23543). The source model has a 263-way
isolated-sign classifier. Our phrase model learns a replacement head.
https://github.com/AI4Bharat/OpenHands/releases/download/checkpoints_v1/include_stgcn.zip

INCLUDE dataset reference: Sridhar et al. (2020), "INCLUDE: A Large Scale
Dataset for Indian Sign Language Recognition", DOI 10.1145/3394171.3413528.
The pilot clips and their landmark derivatives have separate attribution in
data/DATASET_NOTICE.txt.
