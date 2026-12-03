# -*- mode: ruby -*-
# A throwaway local copy of the whole Qaldyq stack, built from this checkout.
#
#   vagrant up          # create the VM and run ansible/playbooks/site.yml inside it
#   vagrant provision   # run the playbook again after a change
#   vagrant destroy -f  # delete the VM
#
# Afterwards: site http://localhost:18000, Grafana http://localhost:13000,
# Prometheus http://localhost:19090. The ports differ from the main test VM's,
# so both can run at once.

Vagrant.configure("2") do |config|
  config.vm.box = "bento/ubuntu-24.04"
  config.vm.hostname = "qaldyk-vagrant"

  config.vm.network "forwarded_port", guest: 8000, host: 18000, host_ip: "127.0.0.1"
  config.vm.network "forwarded_port", guest: 3000, host: 13000, host_ip: "127.0.0.1"
  config.vm.network "forwarded_port", guest: 9090, host: 19090, host_ip: "127.0.0.1"

  config.vm.provider "virtualbox" do |vb|
    vb.name = "qaldyk-vagrant"
    vb.cpus = 2
    vb.memory = 4096
  end

  # Ansible runs inside the VM, so the host (Windows included) needs only Vagrant and VirtualBox
  config.vm.provision "ansible_local" do |ansible|
    ansible.install = true
    ansible.install_mode = "default"
    ansible.provisioning_path = "/vagrant/ansible"
    ansible.config_file = "/vagrant/ansible/ansible.cfg"
    ansible.playbook = "playbooks/site.yml"
    ansible.groups = { "qaldyk" => ["default"] }
    ansible.extra_vars = {
      qaldyk_user: "vagrant",
      qaldyk_app_dir: "/home/vagrant/qaldyk-server",
      # Clone the commit checked out on the host from the synced folder, no GitHub access needed
      qaldyk_repo_url: "/vagrant",
      qaldyk_version: "HEAD",
    }
  end
end
