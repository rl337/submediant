% Run from a staging directory containing both ACMT checkouts and the two
% clarinet_parameter functions. Write normalized pressure/flow observations.
new='1224538478969a7bbeef4eaecedde9d5e517f770';
old='2a12c94ebde6e71737bea5469ec938abe68b187d';
addpath(new);
addpath([new '/geometries']);
[B,H]=sevenCylinders([]);
assert(nnz(diff(B(1,:))>0)==7 && isempty(H))
[all,bores,holes]=get_clarinet_geometry();
[cfg,notes]=get_clarinet_configurations();
assert(size(holes,1)==24 && nnz(cellfun(@length,cfg(:,2))~=24)==0)
disp([size(bores,1),size(holes,1),bores(end,4),holes(1,4),holes(end,4),size(cfg,1),notes(1)])
bore=[0 .43;.008 .008];
f=40.25:1:2450.25;
[c,rho]=thermoConstants(20,50,.042);
z=rho*c/(pi*.008^2);
load_z=ones(size(f))*z/9;
g=sectionLosses(.004,.004,0,f,20,0,50,.042);
[~,b,y,d]=tmmTonehole(.5,.004,.015,1,g,'',20,0,0,0,0);
r=[b/z;1./(y*z);d];
for dx=[.03 .12 .07]
  branches=[.22 .22+dx;.004 .004;.015 .015;0 0;1 1;0 0];
  r=[r;tmmi(bore,branches,load_z,f,0,20,[],50,.042)];
end
r=[r;tmmi(bore,[],load_z,f,0,20,[],50,.042)];
dlmwrite('ports',[real(r);imag(r)]', 'precision', '%.17g');
format long g
disp([c,rho])
w=[];
f=140:.1:260;
for t=[15 30]
  for rh=[25 75]
    [c,rho,gamma,lv,pr]=thermoConstants(t,rh,.042);
    z=rho*c/(pi*.008^2);
    load_z=ones(size(f))*z/9;
    a=airLosses(f,t,rh,101325);
    [A,B,C,D]=tmmCylCone(.008,.008,.43,a+1i*2*pi*f/c,z);
    ideal=(A.*load_z+B)./(C.*load_z+D)/z;
    damp=tmm(bore,[],load_z,f,1,t,[],rh,.042);
    w=[w;[t rh c rho gamma lv pr a real(ideal) imag(ideal) real(damp) imag(damp)]];
  end
end
dlmwrite('climates',w, 'precision', '%.17g');
addpath(old);
disp(which('sectionLosses'))
for ix=1:4
  row=w(ix,:);
  z=row(4)*row(3)/(pi*.008^2);
  legacy=tmm(bore,[],ones(size(f))*z/9,f,1,row(1),[],row(2),.042);
  target=row(end-2401:end-1201)+1i*row(end-1200:end);
  disp([row(1:2) norm(legacy-target)/norm(target)])
end
