% Run with VKPlate/private on the path.
function q = modes(nx,ny)
  [x,y]=meshgrid((0:nx)/nx,(0:ny)/ny);
  a=sin(pi*x).*sin(pi*y);
  b=sin(2*pi*x).*sin(pi*y);
  c=sin(pi*x).*sin(2*pi*y);
  q=[a(:),b(:),c(:)];
endfunction
ref=modes(8,6);
fine=modes(16,12);
q=fine(:,[2,1,3])*diag([1,-1,-1]);
[aligned,ids]=eigenMAC(ref,8,6,q,16,12,1,3,1,.75,[2,1,3]);
dlmwrite('grid.txt',[ids;aligned],'precision','%.17g');
