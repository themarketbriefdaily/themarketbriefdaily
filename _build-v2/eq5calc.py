r=.10;g=.03;B0=100.0
NI=[None,14.0,15.5,17.0,18.0,19.0]
payout=.40
B=[B0];D=[None]
for t in range(1,6):
    D.append(payout*NI[t]); B.append(B[-1]+NI[t]-D[t])
NI6=NI[5]*(1+g); D6=NI6-g*B[5]
# DDM
pv=lambda x,t:x/(1+r)**t
ddm_exp=sum(pv(D[t],t) for t in range(1,6)); tv=D6/(r-g); ddm_tv=pv(tv,5); V_ddm=ddm_exp+ddm_tv
# RI
RI=[None]+[NI[t]-r*B[t-1] for t in range(1,6)]; RI6=NI6-r*B[5]
ri_exp=sum(pv(RI[t],t) for t in range(1,6)); ri_tv=pv(RI6/(r-g),5); V_ri=B0+ri_exp+ri_tv
# AEG
NIs=NI[:]+[NI6]; Ds=D[:]+[D6]
NI7=NI6*(1+g); AEG={t:NIs[t]+r*Ds[t-1]-(1+r)*NIs[t-1] for t in range(2,7)}
AEG7=NI7+r*D6-(1+r)*NI6
aeg_exp=sum(AEG[t]/(r*(1+r)**(t-1)) for t in range(2,7)); aeg_tv=AEG7/((1+r)**5*(r-g))/r
V_aeg=NI[1]/r+aeg_exp+aeg_tv
# FCFE with net borrowing: reinvestment; define FCFE = D (all paid out)
if __name__=="__main__":
    print(B,D,NI6,D6); print(V_ddm,ddm_exp,ddm_tv); print(RI,RI6,V_ri,ri_exp,ri_tv); print(AEG,AEG7,V_aeg,NI[1]/r,aeg_exp,aeg_tv)
