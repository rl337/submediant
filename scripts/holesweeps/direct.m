% Add the pinned ACMT directory to Octave's path before running.
bore=[0 .43;.008 .008];
[c,rho]=thermoConstants(20,50,.042);
z=rho*c/(pi*.008^2);
f=40.25:.125:2450.25;
g=sectionLosses(.004,.004,0,f,20,0,50,.042);
[~,b,y,d]=tmmTonehole(.5,.004,.015,1,g,'',20,0,0,0,0);
data=[b/z;1./(y*z);d];
for mm=[30 120 70 95]
  holes=[.22 .22+mm/1000;.004 .004;.015 .015;0 0;1 1;0 0];
  solve=@(fr) tmmi(bore,holes,ones(size(fr))*z/9,fr,0,20,[],50,.042);
  response=solve(f);
  data=[data;response];
  m=abs(response);
  indices=find(m(2:end-1)>m(1:end-2) & m(2:end-1)>m(3:end))+1;
  low=indices(f(indices)<500);
  high=indices(f(indices)>=500 & f(indices)<=2450);
  local=[];
  for center=f([low(1),high(1:2)])
    for step=[1/512,1/65536]
      grid=center+(-64:64)*step;
      r=solve(grid);
      [peak,i]=max(abs(r));
      assert(i>1 && i<129 && nnz(abs(r)==peak)==1);
      center=grid(i);
      local=[local;r];
    end
  end
  dlmwrite(sprintf('local%d',mm),[real(local);imag(local)]','precision','%.17g');
end
dlmwrite('sweeps',[real(data);imag(data)]','precision','%.17g');
