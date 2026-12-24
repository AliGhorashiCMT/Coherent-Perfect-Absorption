import scipy as sp
import numpy as np
from numpy import sqrt, linspace, zeros, ones, argmin, log, unravel_index
from numpy.linalg import det, eig
from utils import e_r_cpa_numerator, e_r_cpa, h_r_cpa, hl2, hl2prime, hl1, hl1prime, hbar, c
from scipy.special import jv, hankel2, yv, spherical_jn, spherical_yn
from numpy import sqrt, heaviside, pi, roots
from scipy.special import hankel1e, hankel2e

# The function `sphere_polarizability_denom`, defined below, gives the denominator of the multipolar polarizability for a metallic sphere in vacuum (which should go to zero at the multipolar resonance) (see **Equation 9** of the Supplementary Information of the following paper: [A generalized non-local optical response theory for plasmonic nanostructures](https://static-content.springer.com/esm/art%3A10.1038%2Fncomms4809/MediaObjects/41467_2014_BFncomms4809_MOESM289_ESM.pdf)). 
def sphere_polarizability_denom(l, x, omega, gamma=1e-2, v_F=1e-3, dfrac=0.1, epsilon_infinity=1, epsilon_B=1):
    # l is the angular momentum number
    # x = R*omega/c, where R is the radius, c is the speed of light
    # v_F is the Fermi velocity in units of the speed of light 
    # gamma is the bulk scattering rate, given in units of the plasma frequency
    # omega is the frequency given in units of the plasma frequency, omega_p
    # dfrac is the dimensionless constant such that the diffusion constant D is given by D = dfrac*v_F^2/omega_p
    # epsilon_infinity is the polarization from bound electrons/phonons
    # epsilon_B is the permittivity of the environment
    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
                                              # (corresponding to the permittivity of the sphere 
    beta = sqrt(3/5)*v_F # Corresponds to pressure forces, valid in the high-frequency limit
    omega_p = 1 # Plasma frequency in the units of the plasma frequency lol...
    D = dfrac*(v_F**2)/omega_p # Diffusion constant
    
    eta_sqrd = beta**2 + D*gamma - 1j*D*omega 
    knl_sqrd = (epsilon/(epsilon_infinity-epsilon))*(1/eta_sqrd)*(1/omega**2)*(1/epsilon_infinity)  
    knl = sqrt(knl_sqrd) # k_nl * R in standard notation will be given by k_nl * x 

    z = x * knl # longitudinal mode's normalized wavenumber
    delta = (l/epsilon_infinity)*(epsilon-epsilon_infinity)*(spherical_jn(l, z)/(z*spherical_jn(l, z, derivative=True)))
    # The expression for delta could be numerically unstable in some regions...I have not had issues with this so far though...
    return l*epsilon + (l+1)*(1+delta)*epsilon_B

# We now implement the same function as `sphere_polarizability_denom` but in terms of the explicit boundary conditions (purely as a sanity check): 
def sphere_polarizability_denom_mat(l, x, omega, gamma=1e-2, v_F=1e-3, dfrac=0.1, epsilon_infinity=1, epsilon_B=1):
    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
                                              # (corresponding to the permittivity of the sphere 
    beta = sqrt(3/5)*v_F # Corresponds to pressure forces, valid in the high-frequency limit
    omega_p = 1 # Plasma frequency in the units of the plasma frequency lol...
    D = dfrac*(v_F**2)/omega_p # Diffusion constant
    
    eta_sqrd = beta**2 + D*gamma - 1j*D*omega 
    knl_sqrd = (epsilon/(epsilon_infinity-epsilon))*(1/eta_sqrd)*(1/omega**2)*(1/epsilon_infinity)  
    knl = sqrt(knl_sqrd) # k_nl * R in standard notation will be given by k_nl * x 

    z = x * knl # longitudinal mode's normalized wavenumber

    row_1 = [-1, 1, -1/(epsilon_infinity*z**2)] 
    # Continuity of the potential at the boundary of the sphere
    row_2 = [epsilon_B*(l+1), epsilon_infinity*l, -spherical_jn(l, z, derivative=True)/(z*spherical_jn(l, z))]
    # Continuity of the normal component of the displacement field (only the part not associated with free charges) at the boundary of the sphere
    row_3 = [0, l, (spherical_jn(l, z, derivative=True)/(z*spherical_jn(l, z)))/(epsilon-epsilon_infinity)]
    # Hard wall boundary condition 
    mat = np.array([row_1, row_2, row_3], dtype=complex)
    return det(mat)

# Vectorize the function `sphere_polarizability_denom_mat`, defined above
sphere_polarizability_denom_mat_array = np.vectorize(sphere_polarizability_denom_mat, otypes=[complex])

def void_polarizability_denom(l, x, omega, gamma=1e-2, v_F=1e-3, dfrac=0.1, epsilon_infinity=1, epsilon_B=1):
    # l is the angular momentum
    # x = R*omega/c, where R is the radius, c is the speed of light
    # v_F is the Fermi velocity in units of the speed of light 
    # gamma is the bulk scattering rate, given in units of the plasma frequency
    # omega is the frequency given in units of the plasma frequency
    # dfrac is a dimensionless prefactor of the diffusion constant
    # epsilon_infinity accounts for the polarization from bound electrons/phonons
    # epsilon_B is the permittivity of the environment

    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
                                              # (corresponding to the permittivity of the sphere 
    beta = sqrt(3/5)*v_F # Corresponds to pressure forces
    omega_p = 1 # Plasma frequency in the units of the plasma frequency lol...
    D = dfrac*(v_F**2)/omega_p # Diffusion constant
    
    eta_sqrd = beta**2 + D*gamma - 1j*D*omega
    knl_sqrd = (epsilon/(epsilon_infinity-epsilon))*(1/eta_sqrd)*(1/omega**2)*(1/epsilon_infinity)  
    knl = sqrt(knl_sqrd) # k_nl * R will be given by k_nl * x 
    z = x * knl # longitudinal mode
    z = np.where(z.imag < 0, -z, z) # Make sure field decays at infinity

    #delta = hl1(1, z)/(z*hl1_prime(1, z))
    delta = 1/(l-z*hankel1e(l+3/2, z)/hankel1e(l+1/2, z))*(l+1)*(epsilon_infinity-epsilon)/epsilon_infinity
    #delta = (z+1j)/(1j*z**2-2*z-2j) # More numerically stable
    #return 3*epsilon + 2*(1-epsilon)*(1/2+delta) # Old code for l=1
    return (l+1)*epsilon + l*epsilon_B*(1+delta)

# We implement the same function but now explicitly in terms of the boundary conditions: 
def void_polarizability_denom_mat(l, x, omega, gamma=1e-2, v_F=1e-3, dfrac=0.1, epsilon_infinity=1, epsilon_B=1):
    # l is the angular momentum
    # x = R*omega/c, where R is the radius, c is the speed of light
    # v_F is the Fermi velocity in units of the speed of light 
    # gamma is the bulk scattering rate, given in units of the plasma frequency
    # omega is the frequency given in units of the plasma frequency
    # dfrac is a dimensionless prefactor of the diffusion constant
    # epsilon_infinity accounts for the polarization from bound electrons/phonons
    # epsilon_B is the permittivity of the environment

    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
                                              # (corresponding to the permittivity of the sphere 
    beta = sqrt(3/5)*v_F # Corresponds to pressure forces
    omega_p = 1 # Plasma frequency in the units of the plasma frequency lol...
    D = dfrac*(v_F**2)/omega_p # Diffusion constant
    
    eta_sqrd = beta**2 + D*gamma - 1j*D*omega
    knl_sqrd = (epsilon/(epsilon_infinity-epsilon))*(1/eta_sqrd)*(1/omega**2)*(1/epsilon_infinity)  
    knl = sqrt(knl_sqrd) # k_nl * R will be given by k_nl * x 
    z = x * knl # longitudinal mode
    z = np.where(z.imag < 0, -z, z) # Make sure field decays at infinity

    row_1 = [-1, 1, -1/(epsilon_infinity*z**2)]
    row_2 = [epsilon_B*l, epsilon_infinity*(l+1), (l*hankel1e(l+1/2, z)-z*hankel1e(l+3/2, z))/((z**2)*hankel1e(l+1/2, z))]
    row_3 = [epsilon_B*l, 0, (epsilon/(epsilon-epsilon_infinity))*(l*hankel1e(l+1/2, z)-z*hankel1e(l+3/2, z))/((z**2)*hankel1e(l+1/2, z)) ]
    mat = np.array([row_1, row_2, row_3], dtype=complex)
    return det(mat)
    
void_polarizability_denom_mat_array = np.vectorize(void_polarizability_denom_mat, otypes=[complex])


# We implement the six linear equations above in matrix form in the function, `nanoshell_plasmon_mat`, below. We also independently implement, `nanoshell_plasmon`, which gives the analytically derived dispersion relation. 

def nanoshell_plasmon(l, x_1, x_2, omega, epsilon_1=1, epsilon_2=1, epsilon_infinity=1, gamma=1e-2, v_F=5e-3, dfrac=0.5):
    epsilon = epsilon_infinity - 1/(omega**2+1j*omega*gamma) # Drude dielectric funtion 
    beta = np.sqrt(3/5) * v_F # Hydrodynamic pressure correction
    D = dfrac * v_F**2 # Diffusion constant 
    eta_sqrd = beta**2 + D * (gamma - 1j*omega)
    knl_sqrd = (omega*(omega + 1j*gamma) - 1/epsilon_infinity) / (eta_sqrd * omega**2)
    knl = np.sqrt(knl_sqrd + 0j)
    
    knl = np.where(knl.imag < 0, -knl, knl)
    z_1 = knl*x_1; z_2 = knl*x_2; 

    A_l = (l+1)*epsilon/l + epsilon_1 - (l+1)*(epsilon_1/epsilon_infinity)*(epsilon_infinity-epsilon)*1j/z_1
    B_l = epsilon - epsilon_1 - l*(epsilon_1/epsilon_infinity)*(epsilon_infinity-epsilon)*1j/z_1

    rhs_num = B_l*(x_1/x_2)**(2*l+1) - (l/(l+1))*A_l
    rhs_denom = B_l*(x_1/x_2)**(2*l+1) + A_l

    lhs_denom = epsilon-1j*(epsilon_2/epsilon_infinity)*(l+1)*(epsilon_infinity-epsilon)/(z_2)
    lhs_num = epsilon_2
    return (l/((2*l+1)*epsilon))*(lhs_num*rhs_denom - rhs_num*lhs_denom)


def nanoshell_plasmon_mat(l, x_1, x_2, omega, epsilon_1=1, epsilon_2=1, epsilon_infinity=1, gamma=1e-2, v_F=5e-3, dfrac=0.5):
    # omega, gamma are given in units of omega_p, x_1 = R_1*omega/c, x_2 = R_2*omga/c, l is angular momentum
    # epsilon_1, epsilon_2, epsilon_infinity are the permittivity of the core, the environment, and the bound electron contribution
    # to the permittivity of the shell, respectively. 
    beta = np.sqrt(3/5) * v_F; D = dfrac * v_F**2 
    eta_sqrd = beta**2 + D * (gamma - 1j*omega)
    knl_sqrd = (omega*(omega+1j*gamma) - 1/epsilon_infinity)/(eta_sqrd * omega**2)
    knl = np.sqrt(knl_sqrd + 0j)
    knl = np.where((knl*x_1).imag < 0, -knl, knl)
    # knl in our code is written such that k_nl*x_1, k_nl*x_2 are k_nl*R_1 and k_nl*R_2 in standard notation
    z_1 = knl*x_1; z_2 = knl*x_2; ratio = x_2/x_1

    def normalized_hankel(z, z_ref, kind):
        """
        Returns:
            h_l(z) / h_l(z_ref)
            h_l'(z) / h_l(z_ref)

        The prime differentiates the numerator with respect to z;
        z_ref is held fixed.
        """
        nu = l + 0.5 # Since spherical hankel functions correspond to regular Hankel functions of 
                     # Half integer orders
        if kind == 1:
            scaled = hankel1e; phase = np.exp(1j * (z - z_ref))
        else:
            scaled = hankel2e; phase = np.exp(-1j * (z - z_ref))
        h_scaled = scaled(nu, z)
        h_next_scaled = scaled(nu + 1, z)
        denominator = scaled(nu, z_ref)
        # h_l(z) = sqrt(pi/(2*z)) H_{l+1/2}(z)
        prefactor = (np.sqrt(z_ref + 0j) / np.sqrt(z + 0j)) * phase / denominator
        value = prefactor * h_scaled
        # h_l'(z) = (l/z)*h_l(z) - h_{l+1}(z)
        derivative = prefactor * ((l/z)*h_scaled - h_next_scaled)
        return value, derivative

    # First-kind solution normalized at R1.
    h1_R1, h1_R1_prime = normalized_hankel(z_1, z_1, 1)
    h1_R2, h1_R2_prime = normalized_hankel(z_2, z_1, 1)

    # Second-kind solution normalized at R2.
    h2_R1, h2_R1_prime = normalized_hankel(z_1, z_2, 2)
    h2_R2, h2_R2_prime = normalized_hankel(z_2, z_2, 2)

    row_1 = [-1, 1, 1, -h1_R1/(epsilon_infinity*z_1**2), -h2_R1/(epsilon_infinity*z_1**2), 0]
    # continuity of the potential at the inner boundary
    row_2 = [0, ratio**l, ratio**(-l-1), -h1_R2/(epsilon_infinity*z_1**2), -h2_R2/(epsilon_infinity*z_1**2), -1]
    # continuity of the potential at the outer boundary
    row_3 = [-l*epsilon_1, l*epsilon_infinity, -(l+1)*epsilon_infinity, -h1_R1_prime/z_1, -h2_R1_prime/z_1, 0]
    # continuity of the displacement field's normal component at the inner shell boundary
    row_4 = [0, l*(ratio**l)*epsilon_infinity, -(l+1)*(ratio**(-l-1))*epsilon_infinity, -ratio*h1_R2_prime/z_1, -ratio*h2_R2_prime/z_1, (l+1)*epsilon_2]
    # continuity of the displacement field's normal component at the outer shell boundary
    row_5 = [0, 0, 0, eta_sqrd*z_2*h1_R2_prime, eta_sqrd*z_2*h2_R2_prime, (epsilon_2/epsilon_infinity)*(l+1)*x_1**2/omega**2]
    # null normal component of the free charge current at the outer boundary
    row_6 = [(epsilon_1/epsilon_infinity)*l*x_1**2/omega**2, 0, 0, -eta_sqrd*z_1*h1_R1_prime, -eta_sqrd*z_1*h2_R1_prime, 0]
    # null normal component of the free charge current at the inner boundary
    mat = np.array([row_1, row_2, row_3, row_4, row_5, row_6], dtype=complex)
    return det(mat)
    
nanoshell_plasmon_mat_array = np.vectorize(nanoshell_plasmon_mat, otypes=[complex])



def local_dispersion(l, s, epsilon_1=1, epsilon_2=1, epsilon_infinity=1, gamma=0.01): # s is R_1/R_2
    # epsilon_1 is the permittivity of the core
    # epsilon_2 is the permittivity of the environment
    # epsilon_infinity is the contribution to the permittivity of the shell from bound electrons/phonons
    A = l*(l+1)*(s**(2*l+1)-1); B_1 = -(epsilon_1+epsilon_2)*l*(l+1)*(s)**(2*l+1);
    B_2 = -(epsilon_2*(l+1)**2 + epsilon_1*l**2)
    B = B_1 + B_2
    C = l*(l+1)*epsilon_1*epsilon_2*(s**(2*l+1)-1)
    epsilons = roots([A, B, C])
    omegas = []
    for epsilon in epsilons: 
        omegas.append(roots([epsilon_infinity-epsilon, 1j*gamma*(epsilon_infinity-epsilon), -1])[0].item())
    return omegas

def local_dispersion_mat(l, omega, s, epsilon_1=1, epsilon_2=1, epsilon_infinity=1, gamma=0.01): # s is R_1/R_2
    epsilon = epsilon_infinity - 1/(omega*(omega+1j*gamma)) # permittivity of the shell
    row_1 = [-1, 1, 1, 0] # continuity of the potential across the inner boundary
    row_2 = [-l*epsilon_1, l*epsilon, -(l+1)*epsilon, 0] # continuity of the normal component of the displacement field across the inner boundary
    row_3 = [0, s**(-l), s**(l+1) , -1] # Continuity of the potential across the outer boundary
    row_4 = [0, epsilon*l*s**(-l), -epsilon*(l+1)*s**(l+1), (l+1)*epsilon_2]
    mat = np.array([row_1, row_2, row_3, row_4], dtype=complex)
    return det(mat)

# Vectorize the same function as above. 
local_dispersion_mat_array = np.vectorize(local_dispersion_mat, otypes=[complex])