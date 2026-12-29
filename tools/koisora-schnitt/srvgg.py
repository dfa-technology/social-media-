import torch, torch.nn as nn, torch.nn.functional as F
class SRVGGNetCompact(nn.Module):
    def __init__(s, num_in_ch=3, num_out_ch=3, num_feat=64, num_conv=32, upscale=4):
        super().__init__(); s.upscale=upscale; s.body=nn.ModuleList()
        s.body.append(nn.Conv2d(num_in_ch,num_feat,3,1,1)); s.body.append(nn.PReLU(num_parameters=num_feat))
        for _ in range(num_conv):
            s.body.append(nn.Conv2d(num_feat,num_feat,3,1,1)); s.body.append(nn.PReLU(num_parameters=num_feat))
        s.body.append(nn.Conv2d(num_feat,num_out_ch*upscale*upscale,3,1,1)); s.upsampler=nn.PixelShuffle(upscale)
    def forward(s,x):
        out=x
        for m in s.body: out=m(out)
        out=s.upsampler(out)
        return out + F.interpolate(x, scale_factor=s.upscale, mode='nearest')
def load(path):
    m=SRVGGNetCompact(); sd=torch.load(path,map_location='cpu'); sd=sd.get('params',sd.get('params_ema',sd))
    m.load_state_dict(sd,strict=True); m.eval(); return m
